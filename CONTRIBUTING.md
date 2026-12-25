# Contribuir com o perfil

Para reproduzir o [exemplo de custo por pedido](examples/cloud-cost/README.md), use Git e Node.js 22 ou superior. Os dados são sintéticos e os testes rodam sem API externa.

```sh
node --test examples/cloud-cost/review.test.mjs
node scripts/render.mjs --check
```

A suíte deve passar e o segundo comando deve sair sem diferenças. Se o custo total subir junto com o volume, compare o custo por pedido antes de concluir que há capacidade ociosa.

## Atualizar o perfil

1. Edite [data/profile.json](data/profile.json) para mudar os dados estruturados. Os blocos delimitados por `gen:` no README são gerados.
2. Rode `node scripts/render.mjs` e revise `git diff -- README.md data/profile.cli.json`. O [gerador](scripts/render.mjs) atualiza as seções do perfil e os dados do CLI.
3. Execute `node scripts/render.mjs --check` novamente. Se houver divergência, confira a fonte e os arquivos gerados no mesmo commit.

Para revisar os exemplos, comece pela [política de ferramentas](examples/cloud-cost/review.mjs). Mantenha separados o cálculo do custo e a autorização para agir sobre o serviço.

## Atualizar as métricas

O workflow [Metrics](.github/workflows/metrics.yaml) gera `metrics/github-metrics.svg` no agendamento diário e em `workflow_dispatch`. Um push em `main` só dispara o job quando o próprio workflow, o runner ou a action de proposta mudam. O SVG continua publicado por pull request de revisão.

O job executa o renderer [lowlighter/metrics](https://github.com/lowlighter/metrics) no SHA `65836723097537a54cd8eb90f61839426b4266b6` com Node.js 20. A action oficial baixa uma imagem Docker de cerca de 850MB em cada execução. O script [scripts/run-metrics.sh](scripts/run-metrics.sh) instala as dependências com `npm ci` e usa o Chrome do runner. O `npm ci` desse renderer precisa dos scripts nativos do `sharp`. O download do Chromium do Puppeteer fica desligado.

Instale Task, Lefthook, Gitleaks, Python 3, yamllint e Node.js. Execute `task setup` ou o alias `task hooks` em cada clone. O Lefthook roda `task staged` e valida a mensagem com Git e Python. Antes do push, verifica as mensagens dos commits enviados ao destino e executa `task check`. Se faltar histórico, busque as referências do destino e tente novamente.

Execute `task gate:changed` para conferir o diff desde a base comum com `origin/main` e rodar todas as verificações do projeto. No pull request, o CI verifica as mensagens e executa o mesmo comando com o SHA da base.

## Antes de abrir o PR

Crie uma branch a partir de `main`. Use um título no formato `docs: descreve a validação local` e explique o comportamento esperado, o que mudou e como reproduzir o teste. Identifique o que ficou sem validação. Revise `git diff --cached` antes do commit.

Para relatar uma vulnerabilidade, use o canal privado de segurança do repositório, se disponível. Caso contrário, peça um canal privado ao responsável. Remova dados pessoais e credenciais das evidências.
