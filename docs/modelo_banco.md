# Modelo do banco de dados

```mermaid
erDiagram
    MEDICAMENTO ||--o{ LOTE : possui
    LOTE ||--o{ MOVIMENTACAO : registra
    USUARIO o|--o{ MOVIMENTACAO : realiza

    MEDICAMENTO {
        bigint id PK
        boolean ativo
        string nome
        string principio_ativo
        string concentracao
        string forma_farmaceutica
        string volume
        string apresentacao
        text indicacao
        text descricao
        text bula_texto
        string imagem
        string bula_pdf
        integer estoque_minimo
    }

    LOTE {
        bigint id PK
        bigint medicamento_id FK
        string numero_lote
        integer quantidade
        date data_fabricacao
        date data_validade
    }

    MOVIMENTACAO {
        bigint id PK
        bigint lote_id FK
        string tipo
        integer quantidade
        datetime data_hora
        bigint usuario_id FK
        string observacao
    }

    USUARIO {
        bigint id PK
        string username
    }
```

## Campos

### Medicamento

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `id` | Chave primária | Identificador do medicamento. |
| `ativo` | Booleano | Indica se aparece no estoque ativo; permite inativação sem apagar o registro. |
| `nome` | Texto, até 150 caracteres | Nome de exibição. |
| `principio_ativo` | Texto, até 150 caracteres | Princípio ativo do medicamento. |
| `concentracao` | Texto, até 50 caracteres | Concentração informada no cadastro. |
| `forma_farmaceutica` | Texto, até 50 caracteres | Forma farmacêutica. |
| `volume` | Texto opcional, até 50 caracteres | Volume da apresentação. |
| `apresentacao` | Texto opcional, até 100 caracteres | Detalhes da embalagem. |
| `indicacao`, `descricao`, `bula_texto` | Texto opcional | Informações complementares e texto da bula. |
| `imagem`, `bula_pdf` | Arquivo opcional | Caminho gerenciado pelo armazenamento de mídia. |
| `estoque_minimo` | Inteiro não negativo | Limite usado para alertar necessidade de reposição. |

### Lote

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `id` | Chave primária | Identificador do lote. |
| `medicamento_id` | FK para `Medicamento`, `PROTECT` | Impede apagar o medicamento enquanto houver lote relacionado. |
| `numero_lote` | Texto, até 50 caracteres | Código impresso no lote. |
| `quantidade` | Inteiro não negativo | Saldo atual; só pode ser alterado por movimentação depois da criação. |
| `data_fabricacao` | Data | Fabricação; não pode estar no futuro. |
| `data_validade` | Data | Validade; não pode preceder a fabricação. |

### Movimentacao

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `id` | Chave primária | Identificador da movimentação. |
| `lote_id` | FK para `Lote`, `PROTECT` | Lote afetado; preserva o histórico e impede apagar lote movimentado. |
| `tipo` | Escolha | `entrada` ou `saida`. |
| `quantidade` | Inteiro positivo, mínimo 1 | Unidades recebidas ou retiradas. |
| `data_hora` | Data e hora automática | Momento em que a movimentação foi registrada. |
| `usuario_id` | FK opcional, `SET_NULL` | Usuário responsável; permanece nulo em dados importados ou após remoção de usuário. |
| `observacao` | Texto opcional, até 255 caracteres | Motivo ou contexto da movimentação. |

Cada novo lote cria uma movimentação de entrada inicial. A migration `0005` registra o saldo dos lotes já existentes como observação `Saldo inicial`. O campo `Lote.quantidade` continua sendo o saldo corrente e o histórico registra cada alteração.