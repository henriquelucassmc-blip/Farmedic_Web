# Relatório de acessibilidade

## Requisitos implementados

| Requisito | Implementação |
| --- | --- |
| HTML semântico e hierarquia de títulos | Todas as telas têm um único `h1` dentro de `main#conteudo`; listas, seções, cabeçalhos e tabela usam elementos semânticos. Templates em `estoque/templates/estoque/` e `estoque/templates/registration/login.html`. |
| Tipografia | `body` parte de `1rem` (16px); texto, controles, links, mensagens e alvos menores têm piso de 16px; cabeçalhos e resumo mantêm tamanho maior. Regras comuns em `estoque/static/estoque/css/brand.css`. |
| Contraste | Tokens, estados, links, botões, placeholder, contorno de campo e foco verificados pela fórmula de luminância relativa WCAG. Resultados abaixo. |
| Teclado e foco | Link de salto é o primeiro elemento focável; `:focus-visible` usa contorno sólido de 3px; controles têm áreas de ação de ao menos 44px. Diálogos recebem foco em Cancelar, fecham com Esc e devolvem foco ao acionador. |
| Formulários | A parcial `_campo_formulario.html` produz `label` associada, texto de ajuda e erros por campo; `_resumo_erros_formulario.html` lista erros no topo. O login usa `autocomplete` apropriado. Validações do servidor permanecem autoritativas. |
| Mensagens | `_mensagens.html` anuncia sucesso com `role="status"` e erro com `role="alert"`, sempre com prefixo textual. |
| Ações descritivas | Links e botões de edição, remoção, inativação e reativação identificam o medicamento ou lote; texto visualmente oculto é usado quando necessário. |
| Imagens | Imagens de medicamento recebem `alt` com nome e concentração; não há elemento de imagem quando o cadastro não tem arquivo. O logotipo tem texto alternativo. |
| Formulários no navegador | `validacao.js` usa Constraint Validation API ao sair do campo e ao enviar: obrigatoriedade, quantidade inteira, datas e limite de saída conforme o saldo da opção escolhida. Erros têm texto, `aria-invalid`, `aria-describedby`, resumo e foco. |
| Responsividade | Cabeçalho empilha os controles em telas estreitas; formulários e cartões usam largura fluida; somente a região da tabela permite rolagem horizontal e tem rótulo e foco. |
| Movimento reduzido | Transições e animações são reduzidas por `prefers-reduced-motion`. |
| Rolagem de alertas | Os trilhos do dashboard são rotulados, focáveis por teclado e usam `role="list"`/`role="listitem"`. |
| Informação independente de cor | Validade, estoque baixo, entrada e saída são identificados por texto; cor é apenas complementar. |

## Contrastes

Relações calculadas por luminância relativa WCAG. O mínimo adotado é 4,5:1 para texto normal e 3:1 para componentes e foco.

| Uso | Texto / primeiro plano | Fundo | Contraste | Resultado |
| --- | --- | --- | ---: | --- |
| Texto principal | `#203632` | `#FFFFFF` | 12,84:1 | Passa |
| Texto secundário | `#4F5F59` | `#FFFFFF` | 6,74:1 | Passa |
| Texto secundário | `#4F5F59` | `#F3F7F5` | 6,24:1 | Passa |
| Link verde | `#176B4B` | `#FFFFFF` | 6,48:1 | Passa |
| Botão verde | `#FFFFFF` | `#176B4B` | 6,48:1 | Passa |
| Botão em hover | `#FFFFFF` | `#10543B` | 8,92:1 | Passa |
| Link e foco azul | `#28677A` | `#FFFFFF` | 6,34:1 | Passa |
| Foco | `#28677A` | `#F3F7F5` | 5,87:1 | Passa |
| Placeholder | `#4F5F59` | `#FFFFFF` | 6,74:1 | Passa |
| Borda de campo | `#687970` | `#FFFFFF` | 4,61:1 | Passa |
| Linha e contorno | `#718078` | `#FFFFFF` | 4,15:1 | Passa |
| Estado vencido | `#873E32` | `#FFF0EC` | 6,84:1 | Passa |
| Estado vence hoje | `#79550A` | `#FFF5D6` | 6,19:1 | Passa |
| Estado a vencer | `#10543B` | `#E7F2EB` | 7,78:1 | Passa |
| Estoque baixo / erro | `#873E32` | `#FFF2EE` | 6,94:1 | Passa |
| Sucesso | `#10543B` | `#E7F2EB` | 7,78:1 | Passa |

O contorno de foco é opaco e tem 3px. A tabela é navegável em uma região própria, evitando rolagem horizontal do documento.

## Telas e arquivos

- Login: `estoque/templates/registration/login.html`, `estoque/static/estoque/css/login.css`.
- Dashboard, estoque e lotes: templates correspondentes em `estoque/templates/estoque/` e CSS por tela em `estoque/static/estoque/css/`.
- Cadastro e edição de medicamento/lote: templates correspondentes e parciais de formulário.
- Registro e relatório de movimentações: `registrar_movimentacao.html`, `relatorio_movimentacoes.html` e seus CSS dedicados.
- Navegação, foco, mensagens e scripts comuns: `_site_header.html`, `_mensagens.html`, `_scripts.html`, `brand.css` e `validacao.js`.
- Testes automatizados: `estoque/tests.py` cobre títulos, labels do login, texto alternativo, fluxo de estoque, filtros e fuso horário.

## Roteiro de teste manual

1. Em cada tela, navegue apenas com Tab e Shift+Tab. Confirme que o primeiro foco revela “Pular para o conteúdo principal”, o foco nunca desaparece e Enter ativa links e botões.
2. No registro de movimentação, tente quantidade zero, decimal, saída acima do saldo e lote vencido. Confirme mensagem textual associada ao campo, anúncio do resumo e foco no primeiro campo inválido.
3. Abra cada diálogo de remoção, confirme foco inicial em Cancelar, fechamento por Esc e retorno do foco ao botão que abriu o diálogo.
4. Aumente o zoom do navegador para 200% e confira ausência de sobreposição e de rolagem horizontal da página.
5. Teste larguras de 320px, 375px, 768px e 1280px. Em 320px, confirme que somente a área da tabela pode rolar horizontalmente.
6. Percorra telas com leitor de tela. Verifique nomes dos controles, anúncios de mensagens, títulos, descrições de imagem e cabeçalhos da tabela.
7. Teste o dashboard com teclado: cada trilho de alertas deve receber foco e permitir navegação horizontal.

Os testes automatizados verificam estrutura e regras essenciais; o roteiro manual com leitor de tela e dispositivo físico ainda precisa ser executado pela equipe.