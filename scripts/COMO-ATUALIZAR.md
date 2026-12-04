# Como atualizar o perfil

1. Edita os textos em `profile.config.json` (nome, contactos, áreas, stack, cartões).
2. Na raiz do repositório, corre:

   ```
   python scripts/build.py
   ```

   O script gera as imagens em `assets/` (versão clara e escura) e reescreve o `README.md`.
3. Confirma o resultado, faz commit e push. O perfil muda assim que o push chega ao GitHub.

`"always_dark": true` no `profile.config.json` faz com que as imagens fiquem sempre escuras, mesmo para quem usa o GitHub em tema claro.

Primeira vez numa máquina nova: `pip install playwright` e depois `python -m playwright install chromium`.

A lista de projetos por tema está em `PORTFOLIO.md` (inglês) e `PORTFOLIO.pt.md` (português). Edita-se à mão.
