# Publicação — Dynamic Sky no catálogo do IngeTrazo

Guia do que já está pronto neste repositório e do que falta para o plugin
aparecer em <https://ingetrazo.com/extensiones> (o catálogo
`ingelibre/ingetrazo-extensions`), seguindo:

- a documentação oficial de plugins:
  <https://github.com/ingelibre/ingetrazo/blob/main/docs/plugins.md>
- as regras do catálogo: `TEMPLATE.toml`, `README.md` e `tools/catalog.py` de
  <https://github.com/ingelibre/ingetrazo-extensions>

> **Estado em 2026-12-27:** repositório, `main`, tags `v1.0.0` e `v1.0.1` e as
> duas Releases publicados em
> <https://github.com/em-rezende/Ingetrazo-igz-dynamic_sky>; a verificação real
> do catálogo (`tools/catalog.py check`) respondeu `All good.`
>
> **1.0.0 — pull request [#569](https://github.com/ingelibre/ingetrazo-extensions/pull/569):**
> aprovado e **integrado**; a ficha `extensions/igz_dynamic_sky.toml` está no
> catálogo desde 2026-12-06.
>
> **1.0.1 — pull request [#704](https://github.com/ingelibre/ingetrazo-extensions/pull/704):**
> altera só a ficha e a captura; quando o check `check` passa, o robô publica
> sozinho como «Comunidade».

---

## O que já está pronto

| Item | Caminho | Observação |
| :--- | :--- | :--- |
| Pacote instalável | `dist/igz_dynamic_sky-1.0.1.zip` | uma pasta `igz_dynamic_sky/` com 15 arquivos: `__init__.py`, `core/`, `tools/`, `i18n/`, `icons/` |
| Gerador do pacote | `tools/build_dist.py` | build determinístico (LF, data e permissões fixas) + SHA-256 |
| Ficha do catálogo | `publish/extensions/igz_dynamic_sky.toml` | `id`, `version`, `license`, `download`, `sha256`, `ingetrazo`, `tags`, `name`, `summary` e `description` em es/en/pt |
| Captura para o catálogo | `screenshots/igz_dynamic_sky.png` | 1200×750, 185 KB (limite do catálogo: 600 KB) |
| Conferência local | `tools/check_entry.py` | aplica as mesmas regras de `tools/catalog.py` antes do PR |
| Repositório Git | `.git`, `.gitattributes`, `.gitignore` | remoto `origin` configurado; `main` e tags publicados |

O ponto de entrada exigido pelo catálogo já está no lugar:
`igz_dynamic_sky/__init__.py` define `def setup(app)` no próprio arquivo raiz do
pacote. O ZIP é gerado a partir do código, sem `__pycache__`/`.pyc` e com finais
de linha LF (o mesmo que o Git guarda), para que o SHA-256 publicado possa ser
reconstruído em qualquer sistema.

---

## 1. Publicar este repositório no GitHub — **feito**

O repositório <https://github.com/em-rezende/Ingetrazo-igz-dynamic_sky> está
público, com descrição preenchida. O remoto `origin` está configurado neste
clone e o `main` já foi enviado (o push usa as suas credenciais/token):

```powershell
git remote -v
git push -u origin main
```

O commit inicial já existe (`git log`). Para trocar o e-mail público dos
commits (o global do Git não está configurado nesta máquina):

```powershell
git config user.email "seu@email"
git commit --amend --reset-author --no-edit
```

---

## 2. Gerar o arquivo de distribuição — **feito**

```powershell
python tools/build_dist.py
```

Saída esperada (o SHA-256 é impresso e é o que vai na ficha):

```
Pacote  : ...\dist\igz_dynamic_sky-1.0.1.zip
Arquivos: 15   Tamanho: 26470 bytes
sha256  : <64 hexadecimais>
```

O ZIP é **reproduzível**: rodar de novo, em outra máquina ou depois de um
`git clone`, produz exatamente os mesmos bytes — e portanto o mesmo SHA-256.

A pasta `dist/` está no `.gitignore`: o pacote **não** vai para o histórico do
repositório, só para a Release (é de lá que o catálogo o baixa).

---

## 3. Criar a tag `v1.0.0` e a Release com o ZIP — **feito**

O catálogo baixa o arquivo de uma URL **com tag** (nunca de `main`), então a
Release é o passo que dá endereço fixo ao pacote.

```powershell
git tag -a v1.0.0 -m "IGZ Dynamic Sky 1.0.0"
git push origin v1.0.0
```

1. GitHub ▸ **Releases** ▸ **Draft a new release**.
2. *Choose a tag*: `v1.0.0` (a tag já enviada) ▸ título `1.0.0`.
3. Anexe **`dist/igz_dynamic_sky-1.0.0.zip`** como *binary asset*.
4. **Publish release**.

Ou, com o `gh` já autenticado como `em-rezende`:

```powershell
gh release create v1.0.0 "dist\igz_dynamic_sky-1.0.0.zip" --target main `
  --title "IGZ Dynamic Sky 1.0.0" --notes-file "dist\RELEASE_NOTES.md"
```

A URL de download passa a ser exatamente a que está na ficha:

```
https://github.com/em-rezende/Ingetrazo-igz-dynamic_sky/releases/download/v1.0.0/igz_dynamic_sky-1.0.0.zip
```

Confira o hash do que está publicado (deve ser igual ao `sha256` da ficha):

```powershell
certutil -hashfile igz_dynamic_sky-1.0.0.zip SHA256
```

---

## 4. Conferir a ficha do catálogo — **feito**

```powershell
python tools/check_entry.py
```

Esperado: `OK: igz_dynamic_sky.toml passa nas regras do catalogo`.

O script confere o que o robô do catálogo confere: campos obrigatórios, `id`
(`^[a-z][a-z0-9_]{1,47}$`), `version`, `license` na lista de licenças livres,
`sha256` de 64 hexadecimais **igual ao do ZIP em `dist/`**, `download` em
`https` apontando para tag (não `main`), `ingetrazo`, 1–4 `tags` da lista fixa,
`es` ou `en` presentes, `summary` até 240 caracteres, captura até 600 KB, o
pacote até 5 MB e o ponto de entrada (`setup(app)` ou subclasse de `Tool`) no
ZIP, lido com `ast`.

### A verificação real do catálogo (a mesma do robô)

Depois de publicar a Release, rode a verificação oficial num clone do
catálogo — ela baixa o ZIP publicado, confere o hash e lê o código:

```powershell
$tmp = Join-Path $env:TEMP 'ingetrazo-extensions-check'
git clone --depth 1 https://github.com/ingelibre/ingetrazo-extensions $tmp
Copy-Item publish/extensions/igz_dynamic_sky.toml "$tmp/extensions/"
Copy-Item screenshots/igz_dynamic_sky.png "$tmp/screenshots/"
python "$tmp/tools/catalog.py" check igz_dynamic_sky
```

Esperado: `Checked 1 entry.` e `All good.` (é o que o check `check` da PR
mostra).

---

## 5. Pull request no catálogo — **integrada: [#569](https://github.com/ingelibre/ingetrazo-extensions/pull/569)** · atualização: [#704](https://github.com/ingelibre/ingetrazo-extensions/pull/704)

A ficha da 1.0.0 foi aprovada e integrada em 2026-12-06. A atualização para a
1.0.1 repetiu o mesmo caminho, num branch novo (`update-igz_dynamic_sky-1.0.1`)
criado a partir do `upstream/main` do fork `ingetrazo-extensions-igz-sunpath`:

1. Fork: <https://github.com/ingelibre/ingetrazo-extensions> (a conta
   `em-rezende` já tem o fork `ingetrazo-extensions-igz-sunpath`; crie o
   branch a partir do `upstream/main`, que é o que a PR usa como base).
2. Envie **somente** estes dois arquivos, com estes caminhos:

   | Do seu repositório | Para o fork |
   | :--- | :--- |
   | `publish/extensions/igz_dynamic_sky.toml` | `extensions/igz_dynamic_sky.toml` |
   | `screenshots/igz_dynamic_sky.png` | `screenshots/igz_dynamic_sky.png` |

3. **Não** altere `reviewed.toml` (é só dos mantenedores) e não toque em
   outras fichas.
4. Abra o pull request para `main` com o corpo abaixo (o mesmo que está em
   `dist/PR_BODY.md`; o da 1.0.0 está no histórico da PR #569).

### Corpo do pull request (copie e cole)

```markdown
- [x] One file `extensions/<id>.toml`, copied from `TEMPLATE.toml` / Un archivo copiado de `TEMPLATE.toml`
- [x] `download` points at a **tag or commit**, not a branch / apunta a una etiqueta o commit, no a una rama
- [x] I tested it with the IngeTrazo version in `ingetrazo` (0.6.6) / La probé con la versión indicada
- [x] The licence in `license` is the one in my code / La licencia es la de mi código
- [x] I did **not** edit `reviewed.toml` (maintainers only) / No toqué `reviewed.toml`

**What does it do? / ¿Qué hace?**

Updates **igz_dynamic_sky** (Dynamic Sky) from 1.0.0 to **1.0.1** — release:
<https://github.com/em-rezende/Ingetrazo-igz-dynamic_sky/releases/tag/v1.0.1>

- **Icons follow the IngeTrazo theme.** Each toolbar/panel icon is now drawn
  from its SVG with `currentColor` and `__ACCENT__` replaced by the colours in
  force — *Icon line colour* and *Accent* — so it matches the native icons in
  Light and Dark. The `*_light.svg` variants are gone: `icons/` holds only
  `dynamic_sky.svg` and `panel.svg`, and the package has 15 files instead of
  17.
- **Toolbar icon size** comes from `views.icons.toolbar_icon_px()` (Normal
  24 px / Extra large 40 px, from *Appearance ▸ Toolbar icons*) and is
  re-applied when the preference changes, instead of a hard-coded 20 px.
- **Toolbar placement** is forced to the top and re-packed right after
  start-up, so a stale `plugins/dynamic_sky/toolbar_pos` no longer leaves the
  toolbar outside the window.
- New screenshot (1200×750, 185 KB).
- `ingetrazo` is now `0.6.6`, the version this release was tested with.

`version = "1.0.1"`, `download` points at the `v1.0.1` tag asset and
`sha256 = 9713d47e9e85d108f37735b528943e3bd37e8953911021007e71ca74c4eb92b4`.
The ZIP is deterministic (LF line endings, fixed date and permissions) and
holds one `igz_dynamic_sky/` folder with `setup(app)` in its `__init__.py`.

No other entry is touched: only `extensions/igz_dynamic_sky.toml` and its
screenshot changed.

**Does it use the network, run programs or delete files? Why? / ¿Usa internet, ejecuta programas o borra archivos? ¿Por qué?**

No. The plugin only works inside IngeTrazo: it reads the active style and the
shadows time from the viewport, its own JSON translation files and SVG icons,
and writes the sky and ground colours through IngeTrazo's own style API
(optionally bumping the scene version so the changes are repainted). It opens
no sockets, starts no processes and never removes files. Its only imports are
PySide6, the application's own `core.i18n`, `views.theme` and `views.icons`
(each wrapped in `try`, so the plugin still loads if they are missing).

Repository: https://github.com/em-rezende/Ingetrazo-igz-dynamic_sky
Release asset: https://github.com/em-rezende/Ingetrazo-igz-dynamic_sky/releases/download/v1.0.1/igz_dynamic_sky-1.0.1.zip
Screenshot: `screenshots/igz_dynamic_sky.png` (1200×750, 185 KB)
```

Depois do envio:

- o robô confere a ficha em cerca de um minuto (campos, licença, hash,
  `setup(app)`) e **lê** o código com `ast`, nunca o executa;
- a primeira ficha de cada extensão é aprovada por uma pessoa; depois disso,
  novas versões vindas da conta de `author_url` que só alterem esta ficha são
  publicadas automaticamente como «Comunidade»;
- a página (<https://ingetrazo.com/extensiones>) se atualiza sozinha após o
  merge.

---

## Nova versão

1. Altere `VERSION` em `igz_dynamic_sky/__init__.py` e `version` em
   `publish/extensions/igz_dynamic_sky.toml`, e rode
   `python tools/build_dist.py --version <nova>`.
2. Publique o novo ZIP numa Release com a nova tag (ex.: `v1.0.2`).
3. Atualize na ficha `version`, `download` e `sha256` com o que o script
   imprimiu; rode `python tools/check_entry.py`.
4. Abra uma nova PR no catálogo mudando **somente** a sua ficha (e a captura,
   se trocar).

O `id` (`igz_dynamic_sky`) **nunca muda**: é a identidade da extensão no
catálogo e o nome da pasta que o IngeTrazo instala em
`%APPDATA%\ingetrazo\plugins\`.

---

## Checklist final

- [x] `python tools/build_dist.py` rodado; ZIP com 15 arquivos (< 5 MB).
- [x] `python tools/check_entry.py` termina com `OK`.
- [x] Ponto de entrada `setup(app)` no `__init__.py` do pacote.
- [x] Repositório público recebeu o `git push` (`main`).
- [x] Tags `v1.0.0` e `v1.0.1` criadas, com as Releases e os ZIPs anexados.
- [x] `sha256` do asset publicado igual ao da ficha (`certutil -hashfile`).
- [x] `ingetrazo` na ficha é a versão em que o plugin foi realmente testado
      (`0.6.6` na 1.0.1).
- [x] `tools/catalog.py check` (o robô do catálogo) termina com `All good.`
- [x] Fork do catálogo com `extensions/igz_dynamic_sky.toml` e
      `screenshots/igz_dynamic_sky.png` (branches `add-igz_dynamic_sky` e
      `update-igz_dynamic_sky-1.0.1`).
- [x] Pull requests: #569 (integrada) e #704 (atualização para 1.0.1).



