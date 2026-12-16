/* GIGI Pães Artesanais — front: carrinho (Alpine), animações (GSAP+Lenis) */

// ---------- store do carrinho ----------
document.addEventListener('alpine:init', () => {
  Alpine.store('cart', {
    aberto: false,
    // carrinho e sempre do navegador do visitante (localStorage): cada IP/dispositivo tem o seu proprio, nada fica no servidor
    itens: (() => { try { return JSON.parse(localStorage.getItem('gigi_cart_v2') || '[]') || []; } catch (e) { localStorage.removeItem('gigi_cart_v2'); localStorage.removeItem('gigi_cart'); return []; } })(),
    abrir() { this.aberto = true; document.body.style.overflow = 'hidden'; },
    fechar() { this.aberto = false; document.body.style.overflow = ''; },
    _salvar() { localStorage.setItem('gigi_cart_v2', JSON.stringify(this.itens)); },
    init() {
      // sincroniza o carrinho com os precos/estoque atuais do site
      fetch('/api/produtos').then(r => r.json()).then(d => {
        const mapa = {};
        (d.produtos || []).forEach(p => { mapa[p.slug] = p; });
        this.itens = this.itens.filter(i => mapa[i.slug]);   // produto fora do ar sai do carrinho
        this.itens.forEach(i => {
          const p = mapa[i.slug];
          i.nome = p.nome;
          const mult = Math.max(1, parseInt(p.multiplo) || 1);
          i.multiplo = mult;
          i.preco = (parseFloat(p.preco_efetivo) || 0) * mult;  // valor da bandeja, igual ao card
          i.estoque = parseInt(p.estoque) || 0;
          i.qtd = Math.max(0, Math.min(Math.round(i.qtd) || 0, this.maxBandejas(i)));  // multiplo mudou (ex.: 4->6): nao deixa qtd passar do estoque
        });
        this.itens = this.itens.filter(i => i.qtd >= 1);
        this._salvar();
      }).catch(() => {});  // sem rede: mantem o carrinho como estava
    },
    toast: '',
    _toastTimer: null,
    add(prod, abrir = false) {
      const existente = this.itens.find(i => i.slug === prod.slug);
      if (existente) existente.qtd += 1; else this.itens.push({ ...prod, qtd: 1 });  // qtd em bandejas (produto simples = 1 un)
      this._salvar();
      this.toast = `✓ ${prod.nome} adicionado ao carrinho`;
      clearTimeout(this._toastTimer);
      this._toastTimer = setTimeout(() => { this.toast = ''; }, 1800);
      if (abrir) this.abrir();
    },
    setQtd(slug, qtd) {
      const it = this.itens.find(i => i.slug === slug);
      if (!it) return;
      const max = this.maxBandejas(it);
      it.qtd = Math.max(0, Math.min(Math.round(qtd), max));
      if (it.qtd < 1) this.itens = this.itens.filter(i => i.slug !== slug);
      this._salvar();
    },
    maxBandejas(it) {
      // estoque em unidades; produto vendido em bandeja divide pelo multiplo
      const e = parseInt(it.estoque);
      if (!Number.isFinite(e) || e <= 0) return 0;
      const mult = Math.max(1, parseInt(it.multiplo) || 1);
      return Math.floor(e / mult);
    },
    totalItens() { return this.itens.reduce((s, i) => s + i.qtd, 0); },  // badge em bandejas/itens adicionados — igual ao stepper do carrinho (bandeja de 2 un mostra "1", nao "2")
    total() { return this.itens.reduce((s, i) => s + i.preco * i.qtd, 0); },
    limpar() { this.itens = []; this._salvar(); localStorage.removeItem('gigi_cart'); }
  });

  // vitrine: botão "+ Quero" lê data-* do botão (so adiciona; nao abre o drawer)
  Alpine.data('vitrine', () => ({
    adicionar(ev) {
      const btn = ev.currentTarget;
      const d = btn.dataset;
      Alpine.store('cart').add({ slug: d.slug, nome: d.nome, preco: parseFloat(d.preco), foto: d.foto, estoque: parseInt(d.estoque || '0') || 0, multiplo: parseInt(d.multiplo || '1') || 1 });
      const antigo = btn.textContent;
      btn.textContent = '✓ Adicionado';
      btn.disabled = true;
      setTimeout(() => { btn.textContent = antigo; btn.disabled = false; }, 900);
    }
  }));

  // lista do drawer
  Alpine.data('carrinhoLista', () => ({
    get itens() { return Alpine.store('cart').itens; },
    maximo(item) {
      // maximo em bandejas (estoque vem em unidades); sem numero finito = sem limite
      const e = parseInt(item.estoque);
      if (!Number.isFinite(e)) return Infinity;
      return Alpine.store('cart').maxBandejas(item);
    },
    aumentar(item) { Alpine.store('cart').setQtd(item.slug, item.qtd + 1); },
    diminuir(item) { Alpine.store("cart").setQtd(item.slug, item.qtd - 1); },  // devolve ao estoque: msg 'ultimos itens' some quando qtd < estoque
    remover(item) { Alpine.store('cart').setQtd(item.slug, 0); },
    total() { return Alpine.store('cart').total(); }
  }));

  // página de checkout
  Alpine.data('checkoutPage', () => ({
    form: { nome: '', whatsapp: '', email: '', tipo: 'entrega', cep: '', cidade: '', endereco: '', numero: '', complemento: '', bairro: '', observacao: '', frete: 0, data_entrega: '', horario_entrega: '' },
    cidades: [],
    bloqueios: [],
    get minData() { // hora local do cliente (Brasil) — nunca toISOString (UTC atrasa a data a noite e bloqueia o pedido)
      const agora = new Date();
      const offset = (agora.getHours() >= 22) ? 2 : 1;
      const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + offset);
      return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
    },
    erro: '',
    enviando: false,
    modalEntrega: false,
    cepMsg: '',
    cepOk: false,
    avisoEntrega: '',
    get itens() { return Alpine.store('cart').itens; },
    total() { return Alpine.store('cart').total(); },
    totalFinal() { return this.total() + (this.form.tipo === 'entrega' ? (parseFloat(this.form.frete) || 0) : 0); },
    mascaraTel(v) {
      let d = (v || '').replace(/\D/g, '').slice(0, 11);
      if (d.length === 11) return `(${d.slice(0,2)})${d.slice(2,3)}.${d.slice(3,7)}.${d.slice(7)}`;
      if (d.length > 7) return `(${d.slice(0,2)})${d.slice(2,3)}.${d.slice(3,7)}.${d.slice(7)}`;
      if (d.length > 3) return `(${d.slice(0,2)})${d.slice(2,3)}.${d.slice(3)}`;
      if (d.length > 2) return `(${d.slice(0,2)})${d.slice(2)}`;
      return d;
    },
    mascaraCep(v) {
      let d = (v || '').replace(/\D/g, '').slice(0, 8);
      return d.length > 5 ? `${d.slice(0,5)}-${d.slice(5)}` : d;
    },
    async buscarCep() {
      this.cepMsg = ''; this.cepOk = false;
      if (!this.form.cidade) return;              // cidade vem primeiro; sem cidade, nem busca
      const d = (this.form.cep || '').replace(/\D/g, '');
      if (d.length === 0) return;                 // CEP opcional: vazio nao faz nada
      if (d.length < 8) return;
      try {
        const resp = await fetch('/api/cep/' + d);
        const data = await resp.json();
        if (!resp.ok) { this.cepMsg = data.erro || 'CEP não encontrado.'; return; }
        // o CEP precisa pertencer a cidade JÁ selecionada — nunca trocamos a cidade por conta propria
        const norm = s => (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
        const achou = this.cidades.find(c => norm(c) === norm(data.cidade));
        if (!achou) {
          this.cepMsg = '';
          this.avisoEntrega = `😔 O CEP ${d} pertence a ${data.cidade ? data.cidade + '/' + data.uf : 'outra região'}, que não está na lista: infelizmente não atendemos por enquanto ou estamos ajustando parceiros para outras cidades — nossa lista muda de vez em quando. Obrigado pela compreensão! Atendemos hoje em: ${this.cidades.join(', ')}.`;
          return;
        }
        if (norm(achou) !== norm(this.form.cidade)) {
          // CEP de outra cidade atendida: nao preenche nada e avisa
          this.form.endereco = ''; this.form.bairro = '';
          this.cepMsg = `O CEP informado é de ${data.cidade}, mas você selecionou ${this.form.cidade}. Corrija a cidade na lista suspensa ou o CEP.`;
          return;
        }
        this.avisoEntrega = '';
        if (data.logradouro) this.form.endereco = data.logradouro;
        if (data.bairro) this.form.bairro = data.bairro;
        this.cepOk = true;
        this.cepMsg = `Endereço encontrado: ${[data.logradouro, data.bairro, data.cidade + '/' + data.uf].filter(Boolean).join(', ')} — só falta o número 🙂`;
      } catch (e) {
        this.cepMsg = 'Não foi possível buscar o CEP. Preencha manualmente.';
      }
    },
    init() {
      fetch('/api/cidades').then(r => r.json()).then(d => { this.cidades = d.cidades || []; }).catch(() => {});
      fetch('/api/bloqueios').then(r => r.json()).then(d => {
        this.bloqueios = d.bloqueios || [];
        this.montarDatas();
      }).catch(() => {});
    },
    montarDatas() {
      // proximos 14 dias a partir de amanha, pulando os dias bloqueados (o cliente so ve datas livres)
      // Regra do corte: depois das 22h, "amanha" NAO aparece — o pedido vai para a fornada seguinte
      // Datas SEMPRE em hora local do navegador (Brasil) — nunca toISOString (que e UTC e atrasa a data a noite)
      const agora = new Date();
      const HORA_CORTE = 22;
      const startOffset = (agora.getHours() >= HORA_CORTE) ? 2 : 1; // depois das 22h pula o amanha
      this.avisoCorte = (startOffset === 2); // banner: pedidos para amanha so ate 22h
      const base = new Date(); base.setHours(12, 0, 0, 0); // meio-dia local: imune a virada de dia/fuso
      const lista = [];
      const nomes = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
      for (let i = startOffset; i <= 14; i++) {
        const d = new Date(base.getTime() + i * 86400000);
        const valor = `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
        if (this.bloqueios.includes(valor)) continue;
        const rotulo = `${nomes[d.getDay()]} ${String(d.getDate()).padStart(2,'0')}/${String(d.getMonth()+1).padStart(2,'0')}/${d.getFullYear()}` + (i === 1 ? ' (amanhã)' : (i === 2 && startOffset === 2 ? ' (depois de amanhã)' : ''));
        lista.push({ valor, rotulo });
      }
      this.datasDisponiveis = lista;
    },
    datasDisponiveis: [],
    avisoCorte: false,
    escolherTipo(t) {
      if (t === 'entrega' && this.total() < 12) {
        this.form.tipo = 'retirada';
        this.avisoEntrega = '🛵 Entrega apenas para pedidos acima de R$ 12,00. Adicione mais itens ou escolha Retirada.';
        return;
      }
      this.form.tipo = t;
      this.avisoEntrega = '';
      if (t === 'entrega') {
        // sem endereco nao da pra cotar frete: foca no primeiro campo vazio da entrega
        const falta = !this.form.cidade ? 'cidade' : (!this.form.endereco ? 'endereco' : (!this.form.numero ? 'numero' : ''));
        if (falta) {
          this.avisoEntrega = '⚠️ Preencha primeiro os dados da entrega (cidade, CEP, rua e número) — eles vão automaticamente preenchidos na sua mensagem para a loja no WhatsApp.';
          this.$nextTick(() => {
            const sel = falta === 'cidade' ? 'select' : `input[x-model="form.${falta}"]`;
            const el = document.querySelector(`[x-show="form.tipo==='entrega'"] ${sel}`) || document.querySelector(`[x-show="form.tipo==='entrega'"] input`);
            if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.focus(); }
          });
          return;
        }
        this.abrirModalEntrega();
      }
    },
    abrirModalEntrega() { this.modalEntrega = true; },
    validarEntrega() {
      this.avisoEntrega = '';
      if (!this.form.cidade || !this.form.endereco || !this.form.numero) {
        this.avisoEntrega = '⚠️ Preencha primeiro os dados da entrega (cidade, CEP, rua e número) — eles vão automaticamente preenchidos na sua mensagem para a loja no WhatsApp.';
        return;
      }
      this.abrirModalEntrega();
    },
    get waCotacaoUrl() {
      const f = this.form;
      const end = [f.endereco, f.numero, f.complemento, f.bairro, f.cidade].filter(Boolean).join(', ');
      const msg = `Oi, GIGI! 👋 Quero cotar a entrega do meu pedido.\n👤 Nome: ${f.nome || '-'}\n📱 Meu WhatsApp: ${f.whatsapp || '-'}\n📍 Endereço de entrega: ${end || 'não preenchi ainda'}\n🛵 Por favor, cotem o frete com os motoboys de app e me passem o valor. Obrigado!`;
      const numero = (window.CFG_WHATSAPP || '5519982627086');
      return `https://wa.me/${numero}?text=${encodeURIComponent(msg)}`;
    },
    async enviar() {
      this.erro = '';
      if (this.itens.length === 0) { this.erro = 'Seu carrinho está vazio.'; return; }
      if (this.form.tipo === 'entrega') {
        if (this.total() < 12) {
          this.escolherTipo('entrega'); // mostra o aviso do minimo
          return;
        }
        if (!this.form.cidade || !this.form.endereco || !this.form.numero) {
          this.escolherTipo('entrega'); // foca no campo que falta + banner
          return;
        }
        // entrega: abre o modal de contato/cotacao de frete ANTES de finalizar
        this.abrirModalEntrega();
        return;
      }
      await this.finalizar();
    },
    async prosseguir() {           // botao "Avançar" do modal: gera resumo + QR do valor completo
      this.modalEntrega = false;
      await this.finalizar();
    },
    async finalizar() {
      this.avisoEntrega = '';   // limpa banner antigo antes de enviar
      if (this.form.data_entrega && this.bloqueios.includes(this.form.data_entrega)) {
        this.erro = 'Não atendemos nessa data. Escolha outra data no calendário.';
        return;
      }
      if (this.form.data_entrega && this.form.data_entrega < this.minData) {
        this.erro = 'Escolha uma data a partir de amanhã.';
        return;
      }
      this.erro = '';
      this.enviando = true;
      try {
        const resp = await fetch('/api/pedido', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            ...this.form,
            whatsapp: this.form.whatsapp.replace(/\D/g, ''),
            // carrinho conta bandejas; backend valida em unidades (lote/estoque)
            itens: this.itens.map(i => ({ slug: i.slug, qtd: i.qtd * (parseInt(i.multiplo) || 1) }))
          })
        });
        const data = await resp.json();
        if (!resp.ok) { this.erro = data.erro || 'Não foi possível registrar o pedido.'; this.enviando = false; return; }
        Alpine.store('cart').limpar();
        this.avisoEntrega = '';   // pedido feito: banner de minimo nao fica grudado
        window.location.href = data.acompanhar;   // tela com QR Code do valor completo (pedido + frete)
      } catch (e) {
        this.erro = 'Falha de conexão. Tente de novo.';
        this.enviando = false;
      }
    }
  }));

  // página de acompanhamento (PIX)
  Alpine.data('paginaPedido', () => ({
    copiado: false,
    get payload() { return (window.PEDIDO && window.PEDIDO.pixPayload) || ''; },
    get whatsappUrl() { return (window.PEDIDO && window.PEDIDO.whatsappUrl) || '#'; },
    get whatsappCancelUrl() { return (window.PEDIDO && window.PEDIDO.whatsappCancelUrl) || '#'; },
    copiar() {
      const el = document.getElementById('pixcopia');
      if (navigator.clipboard) navigator.clipboard.writeText(this.payload);
      if (el) { el.select(); document.execCommand('copy'); }
      this.copiado = true;
      setTimeout(() => this.copiado = false, 2000);
    }
  }));
});

// ---------- animações (scroll nativo: sem Lenis — o smooth artificial causava engasgo/delay) ----------
window.addEventListener('DOMContentLoaded', () => {
  const header = document.getElementById('header');
  // class so muda quando cruza o limite (nada de style recalculo a cada pixel rolado);
  // cor solida, sem backdrop-blur: blur de GPU sobre conteudo rolante travava o scroll
  let headerSolido = false;
  const onScroll = () => {
    const solido = window.scrollY > 40;
    if (solido === headerSolido || !header) return;
    headerSolido = solido;
    header.classList.toggle('header-solido', solido);
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  if (typeof gsap !== 'undefined') {
    gsap.registerPlugin(ScrollTrigger);

    // hero
    gsap.from('.hero-item', { y: 40, opacity: 0, duration: 1, stagger: 0.12, ease: 'power3.out', delay: 0.2 });
    gsap.to('#hero-img', { scale: 1.02, ease: 'none', scrollTrigger: { trigger: 'section', start: 'top top', end: 'bottom top', scrub: true } });

    // marquee infinito
    const mq = document.getElementById('marquee');
    if (mq) {
      const clone = mq.innerHTML;
      mq.innerHTML = clone + clone + clone + clone;
      gsap.to('#marquee', { xPercent: -25, duration: 22, ease: 'none', repeat: -1 });
    }

    // reveals
    gsap.utils.toArray('[data-reveal]').forEach((el) => {
      gsap.from(el, {
        y: 50, opacity: 0, duration: 0.9, ease: 'power3.out',
        scrollTrigger: { trigger: el, start: 'top 88%' }
      });
    });
  }
});
