# 👾 Thanos Sort

> *"Perfectly balanced, as all things should be."*

A sorting algorithm where out-of-order elements don't get moved — they get **eliminated**.

---

## Como funciona

Percorre o array comparando pares adjacentes. Se `arr[i] > arr[i+1]`, rola um número aleatório entre 1 e 10:

- **Par** → elimina o elemento da **esquerda** 🔴
- **Ímpar** → elimina o elemento da **direita** 🟠

Repete até o array estar ordenado. O array final pode ter bem menos elementos que o original. Mas estará **perfeitamente ordenado.**

### Complexidade

| Caso | Complexidade |
|------|-------------|
| Melhor | O(n) — sorte absurda, elimina sempre o certo |
| Pior | O(n²) — sobra 1 elemento (sempre ordenado) |
| Espaço | O(1) — destrói in-place, sem remorso |

---

## Instalação

```bash
pip install -r requirements.txt --break-system-packages
```

## Execução

```bash
python thanos_sort.py
```

## Controles

| Tecla | Ação |
|-------|------|
| `R` | Reinicia com novo array embaralhado |
| `Q` | Sai |

---

## Outros sorts da família

| Sort | O que faz |
|------|-----------|
| **Procrastination Sort** | A cada comparação aumenta o sleep em 5s |
| **Stalin Sort** | Remove elementos fora de ordem, sem julgamento |
| **11 de Setembro Sort** | Remove os 2 maiores elementos até ordenar |
| **Bogosort** | Embaralha aleatoriamente até estar ordenado |
| **Miracle Sort** | Espera raios cósmicos fliparem bits de RAM |
| **Quantum Bogosort** | Embaralha; se errado, destrói o universo |