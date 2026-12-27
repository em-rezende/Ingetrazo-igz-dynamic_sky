
# Céu Dinâmico (`igz_dynamic_sky`)

O **Céu Dinâmico** é um plugin de código aberto para o **IngeTrazo** que adiciona predefinições de cores de céu e solo conforme a hora do dia, modelos baseados em CIE e gradientes personalizados de duas cores diretamente ao estilo da viewport.

- **Autor:** Ezequiel M. Rezende
- **Data:** 2026-12-27
- **Versão:** 1.0.1
- **Licença:** [GPL-3.0-or-later](https://www.gnu.org/licenses/gpl-3.0.html)
  (a mesma do IngeTrazo — veja [LICENSE](https://github.com/ingelibre/ingetrazo/blob/main/LICENSE))

---

![Painel do Céu Dinâmico no IngeTrazo](screenshots/igz_dynamic_sky.png)

---

## Recursos

* **Predefinições por Hora do Dia e Temperatura de Cor (Kelvin):** Inclui predefinições integradas (*Alvorada*, *Manhã*, *Meio-dia*, *Tarde*, *Crepúsculo* e *Noite*), além de seleção contínua de horário no formato `HH:MM` mapeada para temperatura de cor correlata (`2000K`–`9000K`).
* **Modelos de Céu CIE:** Oferece predefinições inspiradas nos modelos **CIE Clear Sky** (*Meio-dia* e *Sol Baixo*) e **CIE Overcast Sky** (*Dia* e *Crepúsculo*), ajustando o contraste entre zênite e horizonte e a modulação cromática do solo.
* **Gradiente Personalizado do Céu:** Permite sobrepor o cálculo automático por horário usando seletores de cor (`RGB`) para **Topo** e **Horizonte**, criando gradientes de duas cores ou fundos sólidos personalizados.
* **Modos de Céu e Solo:**
  * **Tipo de céu:** Alterna entre *Sólido*, *Gradiente* ou *Nenhum*.
  * **Céu dinâmico:** Alterna entre cores dinâmicas por horário (*Ativar*) e o céu estático padrão da viewport (*Desativar*).
  * **Solo dinâmico:** Modula a cor de **Solo de referência** ao longo das horas de luz (*Ativar*), aplica a cor de forma estática com botão **Aplicar** dedicado (*Desativar*) ou remove a sobreposição do solo (*Nenhum*).
* **Sincronização com Sombras:** Lê a hora ativa diretamente do painel **Sombras** do IngeTrazo quando habilitado no modo *Personalizado*.
* **Prévia ao Vivo do Céu:** Exibe uma prévia em tempo real do gradiente e da faixa do solo no painel lateral, acompanhada do horário ativo, temperatura em Kelvin e modo de exibição.
* **Persistência de Estado e Internacionalização:** Salva automaticamente as configurações do painel e o estado das seções recolhíveis via `QSettings`, com arquivos de tradução para 7 idiomas (`en`, `pt-BR`, `es`, `it`, `de`, `fr` e `zh`).
* **Ícones que seguem o tema e a barra de ferramentas:** Os ícones são desenhados a partir do SVG incluído usando as cores do tema do IngeTrazo (*Cor das linhas dos ícones* e *Cor de destaque*), por isso basta um `icons/*.svg` por ícone; a barra de ferramentas acompanha *Aparência ▸ Ícones da barra de ferramentas* (24 px / 40 px) e reaplica o tamanho quando a preferência muda.

---

## Estrutura de Diretórios

```text
igz_dynamic_sky/            # o plugin em si: é esta pasta que você instala
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── panel.py
│   └── sky_adapter.py
├── tools/
│   ├── __init__.py
│   └── dynamic_sky.py
├── icons/
│   ├── dynamic_sky.svg
│   └── panel.svg
└── i18n/
    ├── de.json
    ├── en.json
    ├── es.json
    ├── fr.json
    ├── it.json
    ├── pt-BR.json
    └── zh.json

screenshots/                # material do repositório, não faz parte do plugin
└── igz_dynamic_sky.png
```

---

## Requisitos

* **IngeTrazo** 3D CAD (com suporte a plugins em Python / PySide6)
* Sistemas operacionais: Windows 10/11 ou Linux (Ubuntu 24.04 / 26.04)

---

## Instalação

1. Baixe ou clone este repositório na pasta de plugins do usuário do IngeTrazo:
* **Windows:**
```text
%APPDATA%\IngeTrazo\plugins\igz_dynamic_sky

```


* **Linux:**
```text
~/.local/share/ingetrazo/plugins/igz_dynamic_sky

```




2. Reinicie o **IngeTrazo** ou recarregue os plugins pelo menu da aplicação.
3. Abra o painel **Céu Dinâmico** pela barra de ferramentas ou pelo menu de plugins.

---

## Como Usar

1. **Escolha uma Predefinição ou Horário:** Selecione uma opção em **Predefinição** (como *Meio-dia (12:00)*, *Céu Limpo CIE (12:00)* ou *Dia Encoberto CIE (12:00)*) ou ajuste manualmente a **Hora do dia** (`HH:MM`).
2. **Defina o Tipo e o Modo do Céu:** Escolha *Gradiente*, *Sólido* ou *Nenhum* em **Tipo de céu** e mantenha **Céu dinâmico** em *Ativar* para cores vinculadas ao horário.
3. **Cores Personalizadas do Céu (Opcional):** Marque **Usar cores personalizadas no gradiente do céu** e clique nos seletores de **Topo** e **Horizonte** para definir cores `RGB` próprias.
4. **Configure o Solo (Opcional):** Defina **Solo dinâmico** como *Ativar* (modulado pelo horário) ou *Desativar* (estático), escolha a cor em **Solo de referência** ou clique no botão **Aplicar** ao lado para aplicar o solo imediatamente.
5. **Aplicar na Viewport:** Marque **Atualizar estilo** caso deseje incrementar a versão da cena ativa e clique em **Aplicar** para atualizar a viewport. Use **Redefinir** para voltar aos valores padrão.

---

## Idiomas e Traduções

A interface acompanha automaticamente o idioma ativo do IngeTrazo por meio dos dicionários JSON em `i18n/`:

| Código | Idioma |
| --- | --- |
| `en` | Inglês |
| `pt-BR` | Português (Brasil) |
| `es` | Espanhol |
| `it` | Italiano |
| `de` | Alemão |
| `fr` | Francês |
| `zh` | Chinês |

---

## Desenvolvedor e Atribuição

* **Autor:** Ezequiel M. Rezende — **ARK-Z ARQUITETURA**
* **Site:** <https://em-rezende.github.io>
* **E-mail:** <emrezende@gmail.com>

---

## Licença

Este projeto é um software livre licenciado sob a **GNU General Public License v3.0 ou posterior (GPL-3.0-or-later)**. Consulte o arquivo `LICENSE` para mais detalhes.
