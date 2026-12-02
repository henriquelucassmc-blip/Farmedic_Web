# Como executar o projeto

Siga os passos abaixo para iniciar o servidor local do projeto Django pelo terminal da IDE.

## 1. Acesse a pasta do projeto

Abra o terminal da IDE e navegue até a pasta principal do projeto, onde está localizado o arquivo `manage.py`.

**Exemplo:**

```bash
cd caminho/da/pasta/Estoque2026.2
```

**Importante:** É necessário estar dentro da pasta `Estoque2026.2`, na mesma pasta onde se encontra o arquivo `manage.py`, antes de executar os próximos comandos.

## 2. Ative o ambiente virtual (.venv)

No terminal, execute:

```bash
.\.venv\Scripts\activate
```

Após a ativação, aparecerá `(.venv)` no início da linha de comando.

## 3. Inicie o servidor Django

Com o ambiente virtual ativado e ainda dentro da pasta do projeto, execute:

```bash
python manage.py runserver
```

O servidor estará disponível no endereço:

http://127.0.0.1:8000/

## 4. Encerrar o servidor

Para interromper a execução, pressione `CTRL + C`.

Para desativar o ambiente virtual, execute:

```bash
deactivate
```

## Observações

- Sempre execute os comandos dentro da pasta `Estoque2026.2`.
- Ative a `.venv` antes de iniciar o servidor.
- Não feche o terminal enquanto estiver utilizando o servidor local.
