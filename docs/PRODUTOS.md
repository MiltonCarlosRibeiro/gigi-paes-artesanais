# 📦 Produtos — campos e sistema de desconto

Referência de todos os campos do produto (tabela `produtos` do banco) e de como o
**desconto** funciona em cada lugar do site. Configura tudo em **Admin → Produtos**
(`/admin/produtos`).

---

## 1. Campos do produto

| Campo | Tipo | Obrigatório | O que é / onde aparece |
|---|---|---|---|
| `slug` | texto | sim (gerado) | Identificador único no sistema, criado a partir do nome (`slugify`). Usado na URL interna, no carrinho e no pedido. Não editável depois de criado. |
| `nome` | texto | sim | Nome do card, do carrinho, do pedido, do e-mail e do post do Instagram. |
| `descricao` | texto | não | Descrição curta abaixo do nome no card. |
| `preco` | número R$ | sim | **Preço de CADA unidade.** Em produto vendido em lote (bandeja), informe o preço unitário — o site multiplica pelo `multiplo` e mostra o valor da bandeja. |
| `desconto` | número R$ | não (padrão 0) | Valor em R$ **abatido do preço unitário** (não é %). Ver seção 2. |
| `peso` | texto | não | Texto do balão do botão **(i)** no card. Ex.: `450g`, `60g bandeja com 6 und ≈ 360g`. |
| `tag` | texto | não | Etiqueta dourada no topo da foto do card (ex.: "Mais vendido"). Vazio = sem etiqueta. |
| `selo` | texto | não | Selo verde acima do preço no card. Vazio = o site escolhe sozinho: `bandeja de N un` (se `multiplo > 1`) ou `a unidade`. **Nunca repita o preço no selo** — o preço grande já informa. |
| `estoque` | inteiro | sim (padrão 0) | Estoque em **UNIDADES** (não em bandejas). Em lote, o máximo de bandejas = `estoque // multiplo`. Ao registrar pedido, o estoque é baixado em unidades. 0 = card mostra "Esgotado". |
| `multiplo` | inteiro ≥ 1 | não (padrão 1) | Venda em lote: o pedido só aceita quantidades **múltiplas** deste número (mínimo = 1 bandeja). Ex.: `8` = vende 8, 16, 24...; `6` = bandeja de 6; `1` = vende qualquer quantidade. O carrinho conta em bandejas e converte para unidades no envio. |
| `ordem` | inteiro | não (padrão 0) | Ordem de exibição na vitrine (menor aparece primeiro). Só editável na lista. |
| `ativo` | sim/não | sim (padrão sim) | Visibilidade: produto "no ar" ou "oculto". Altera em lote pela caixa de seleção da lista (rota `visibilidade_lote`). Produto oculto não aparece no site nem pode ser pedido. |
| `foto` | imagem | automática | Gerada automaticamente (nome + logo) ao criar/editar; botão "Regerar imagens" recria todas. |

**Regras de validação (aplicadas no admin e no banco):**
- `preco ≥ 0`, `estoque ≥ 0`, `multiplo ≥ 1`.
- `0 ≤ desconto ≤ preco` — o admin **recusa** e mostra erro se o desconto passar do
  preço (nada é salvo); o banco faz clamp de defesa.
- Pedido recusa item cujo preço ficou zerado por desconto.

---

## 2. Sistema de desconto

O desconto é **sempre em R$ por unidade**, nunca percentual.

### Fórmula
```
preco_efetivo = max(0, preco − desconto)          # por unidade
bandeja       = preco_efetivo × multiplo          # se multiplo > 1
```

Exemplo (rosca húngara): `preco = R$ 6,00`, `desconto = R$ 1,00`, `multiplo = 6`
→ unidade a R$ 5,00 → **bandeja de 6 un a R$ 30,00** (card mostra "De R$ 36,00" riscado
+ chip "-R$ 6,00" = desconto × 6).

A **Rosca Húngara Econômica** (`rosca-hungara-economica`) é a mesma rosca em bandeja
de 2 un: `preco = R$ 6,00`, `multiplo = 2` → card mostra **R$ 12,00**.

### Onde o desconto aparece (sempre com o mesmo valor)
- **Card (vitrine):** preço grande = `preco_efetivo × multiplo` (lote) ou `preco_efetivo`
  (unidade); com desconto, mostra "De R$ …" riscado + chip "-R$ …".
- **Carrinho e checkout:** o preço do item é sincronizado com `/api/produtos`
  (`preco_efetivo × multiplo`) — card e carrinho nunca divergem.
- **Pedido / PIX / e-mail / recibo:** o backend calcula `preco_efetivo × qtd` por item.
- **Posts do Instagram:** `automacao/legendas.py` usa o mesmo preço COM desconto.
- **Mínimo de entrega (R$ 12,00):** usa o total já com desconto aplicado.

### Limites (trava contra desconto abusivo)
1. **Admin** (`/admin/produto/novo` e `/editar`): rejeita `preco < 0` ou
   `desconto < 0` / `desconto > preco` → redireciona com `?erro=...` e **nada é salvo**.
2. **Banco** (`db.criar_produto` / `atualizar_produto`): clamp `desconto ≤ preco`,
   `multiplo ≥ 1`, `estoque ≥ 0`.
3. **Pedido** (`POST /api/pedido`): recusa item com `preco_efetivo ≤ 0`
   ("preço zerado por desconto") — protege contra dados legados já errados no banco.

Resultado: o desconto **nunca** deixa o produto grátis nem com preço negativo.

---

## 3. Fluxo resumido

```
Admin cadastra (preco unitário, multiplo, desconto...)
        │
        ▼
card mostra valor da bandeja (preco_efetivo × multiplo, com "De" riscado se houver desconto)
        │
        ▼
carrinho (localStorage do navegador) conta em bandejas, preço = preco_efetivo × multiplo
        │
        ▼
checkout envia qtd em UNIDADES (bandejas × multiplo)
        │
        ▼
backend valida: ativo, estoque, qtd % multiplo == 0, preco_efetivo > 0
        │
        ▼
pedido salvo com preco_efetivo por unidade · estoque baixado em unidades · PIX com o total
```
