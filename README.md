# Farmedic

Sistema web para controle de estoque e validade de medicamentos. O Farmedic organiza medicamentos e lotes, registra entradas e saídas com rastreabilidade, alerta sobre vencimentos e reposição e apresenta um relatório simples de movimentações.

## Funcionalidades

- Login obrigatório e permissões por ação.
- CRUD de medicamentos e lotes, com inativação e reativação de medicamentos.
- Controle de saldo por lote: a quantidade é atualizada por movimentações, não pela edição do lote.
- Registro de entradas iniciais e histórico de entradas/saídas por usuário.
- Bloqueio de saída acima do saldo e de movimentação em lotes vencidos.
- Alertas de validade e reposição com base nos lotes não vencidos.
- Pesquisa de medicamentos no navegador e relatório com filtros por medicamento, tipo e período.
- Interface responsiva com suporte a teclado e recursos de acessibilidade.

## Tecnologias

Python 3.14, Django 6.1.3, SQLite, HTML5, CSS3, JavaScript puro, Pillow e python-dateutil. Não são usados frameworks front-end.

## Estrutura

```text
config/                  Configuração e URLs do projeto Django
estoque/                 Modelos, formulários, regras, testes e templates
estoque/migrations/      Histórico de schema e migração de dados
estoque/static/          CSS e JavaScript
estoque/fixtures/        Dados demonstrativos sem usuários ou arquivos
docs/                    Relatórios, modelo do banco, fluxograma e slides
manage.py                Comandos administrativos Django
requirements.txt         Dependências diretas
```

## Instalação

Pré-requisitos: Git e Python 3.14. Execute os comandos na pasta clonada, ao lado de `manage.py`.

### Windows PowerShell

```powershell
git clone https://github.com/r0drdev/Farmedic_Web.git
Set-Location Farmedic_Web
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata dados_demo
python manage.py createsuperuser
python manage.py runserver
```

Se o PowerShell bloquear a ativação, permita scripts somente na sessão atual e ative novamente:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Linux ou macOS

```bash
git clone https://github.com/r0drdev/Farmedic_Web.git
cd Farmedic_Web
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata dados_demo
python manage.py createsuperuser
python manage.py runserver
```

Abra `http://127.0.0.1:8000/`. Para conferir a instalação, execute `python manage.py test`. Para parar o servidor, use `Ctrl+C`; para sair do ambiente virtual, use `deactivate`.

As configurações de desenvolvimento funcionam sem variáveis adicionais. Em implantação, defina `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False` e `DJANGO_ALLOWED_HOSTS` como uma lista separada por vírgulas. Não use a chave padrão de desenvolvimento em produção.

### Usuários e permissões

Crie usuários e grupos em `/admin/`, depois associe ao grupo as permissões do app `estoque` abaixo. Todos os usuários autenticados podem consultar o dashboard, estoque, lotes e relatório.

| Grupo sugerido | Permissões recomendadas |
| --- | --- |
| Consulta | `view_medicamento`, `view_lote`, `view_movimentacao` |
| Operador | Permissões de Consulta, `add_lote` e `add_movimentacao` |
| Gerente | Permissões de Operador, `add/change/delete_medicamento` e `add/change/delete_lote` |

As permissões de visualização do Django Admin controlam a administração dos registros; as telas de consulta do sistema exigem login. Atribua somente as ações necessárias a cada pessoa.

## Acessibilidade

As telas incluem estrutura HTML semântica, rótulos associados, mensagens anunciadas, navegação por teclado, foco visível, layout responsivo e contraste verificado. Consulte o [relatório de acessibilidade](docs/relatorio_acessibilidade.md) para os pares de contraste e o roteiro de teste manual.

## Equipe

Líder: Lucas Henrique Clemente Santos,
João Gabriel Lima Rodrigues,
Yago de Oliveira Ferreira,
Nilson Lopes Dos Passos Neto,
João Pedro Silva de Almeida,
Caio Victor Alves Milito,
Jim Állan Vieira Lopes,
Cássio Luan de Oliveira Santos

## Histórico de commits

Consulte o histórico completo com `git log --oneline`.

- Fase 1: configura ambiente, dependências, fixture e arquivos ignorados.
- Fase 2: adiciona movimentações, relatório e alertas de reposição.
- Fase 3: valida formulários no navegador.
- Fase 4: melhora acessibilidade e semântica das telas.
- Fase 5: amplia testes automatizados.
- Fase 6: documenta instalação, acessibilidade e modelo do banco.

## Capturas de tela


![Dashboard do Farmedic](docs/prints/dashboard.png)

![Estoque de medicamentos](docs/prints/estoque.png)

![Relatório de movimentações](docs/prints/movimentacoes.png)

## Documentação do projeto

- [Modelo do banco de dados](docs/modelo_banco.md)
- [Relatório de acessibilidade](docs/relatorio_acessibilidade.md)
- [Fluxograma geral](docs/farmedic_fluxograma.png)
- Slides da apresentação: [Slide Farmedic em PDF](docs/Farmedic_Slides.pdf) | [Slide Farmedic em PowerPoint](docs/Farmedic_Slides.pptx)
- Documentação: [Documentação Farmedic em PDF](docs/DocumentacaoFarmedic.pdf) | [Documentação Farmedic em Word](docs/DocumentacaoFarmedic.docx) 
  
