# Saturn development skill

![AI Assisted](https://img.shields.io/badge/%F0%9F%A4%96_AI-Assisted-success?style=flat-square)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)
![Platform: Sega Saturn](https://img.shields.io/badge/Platform-Sega_Saturn-0060A8?style=flat-square&logo=sega&logoColor=white)

[English](#english) | [Français](#français)

## English

A skill that teaches an AI assistant how to write, port and debug **Sega Saturn** games. It was written
while porting a complete 3D game to the console, and it keeps what was learned: what works, what fails,
and why.

It works with any AI model: it is only Markdown files and Python scripts, in the open
[Agent Skills](https://agentskills.io) format. You can also read it yourself. **The sheets are written in
French**, but the assistant answers in your language.

### Content

| File | Topic |
|---|---|
| `SKILL.md` | Starting point: method and table of common traps |
| `references/hardware.md` | Memory map and main registers |
| `references/toolchain.md` | Compiler, startup code, linking, Sega libraries |
| `references/boot_and_disc.md` | Bootable disc, ISO9660, CUE/BIN, SAROO |
| `references/vdp1.md`, `references/vdp2.md` | The two video chips |
| `references/sound_cd_input.md` | Sound, CD, controllers, saves |
| `references/debugging.md` | Automatic tests with the Mednafen emulator |
| `references/performance.md` | Measuring and speeding up, using both SH-2 processors |
| `references/porting.md` | How to port a game, and how to publish the result |

| Script | Use |
|---|---|
| `scripts/mkcd.py` | Python module that builds a bootable disc image with audio tracks (needs `numpy`) |
| `scripts/run_mednafen.py` | Runs a disc image in Mednafen, takes screenshots, sends keys (Windows only) |
| `scripts/mednafen_state.py` | Reads the processor registers from a Mednafen save state |
| `scripts/fix_sgl_headers.py` | Fixes the Sega headers that come with Jo Engine so that GCC accepts them |

### Install

Clone the repository into the skills folder of your assistant. Keep `saturn-dev` as the folder name.

| Assistant | Command |
|---|---|
| OpenAI Codex, Gemini CLI, GitHub Copilot | `git clone https://github.com/eastchild/saturn-dev-skill ~/.agents/skills/saturn-dev` |
| Claude Code | `git clone https://github.com/eastchild/saturn-dev-skill ~/.claude/skills/saturn-dev` |

For one project only, use the same path inside the project, without `~/`. The assistant then uses the
skill when you talk about Saturn development.

**Another assistant that can read files:** clone the repository anywhere, then add this line to the
instructions file of your project (often `AGENTS.md`):

```
For Sega Saturn development, first read <path>/saturn-dev/SKILL.md and follow it.
```

**A simple chat, or a local model:** paste or attach `SKILL.md`, then only the sheet you need from
`references`. `SKILL.md` is about 10 KB and all the sheets together about 45 KB, so a model with a small
context should get one sheet at a time.

### Good to know

- Most measurements come from the Mednafen emulator. The sheets say when something was not checked on a
  real console.
- No compiler, Sega library, BIOS or game data is included.

### License

MIT: see [LICENSE](LICENSE). Sega Saturn is a trademark of Sega. This project is not
affiliated with Sega.

## Français

Un skill qui apprend à un assistant IA à écrire, porter et déboguer des jeux **Sega Saturn**. Il a été
écrit pendant le portage d'un jeu 3D complet sur la console, et il garde ce qui a été appris : ce qui
marche, ce qui échoue, et pourquoi.

Il marche avec n'importe quel modèle d'IA : ce ne sont que des fichiers Markdown et des scripts Python, au
format ouvert [Agent Skills](https://agentskills.io). Tu peux aussi le lire toi-même. Les fiches sont en
français, mais l'assistant répond dans ta langue.

### Contenu

| Fichier | Sujet |
|---|---|
| `SKILL.md` | Point de départ : méthode et tableau des pièges courants |
| `references/hardware.md` | Carte mémoire et registres principaux |
| `references/toolchain.md` | Compilateur, démarrage, édition de liens, bibliothèques Sega |
| `references/boot_and_disc.md` | Disque qui démarre, ISO9660, CUE/BIN, SAROO |
| `references/vdp1.md`, `references/vdp2.md` | Les deux puces vidéo |
| `references/sound_cd_input.md` | Son, CD, manettes, sauvegarde |
| `references/debugging.md` | Tests automatiques avec l'émulateur Mednafen |
| `references/performance.md` | Mesurer et accélérer, avec les deux processeurs SH-2 |
| `references/porting.md` | Porter un jeu, puis le publier |

| Script | Rôle |
|---|---|
| `scripts/mkcd.py` | Module Python qui crée une image de disque avec pistes audio (demande `numpy`) |
| `scripts/run_mednafen.py` | Lance une image dans Mednafen, prend des captures, envoie des touches (Windows seulement) |
| `scripts/mednafen_state.py` | Lit les registres des processeurs dans une sauvegarde d'état Mednafen |
| `scripts/fix_sgl_headers.py` | Corrige les en-têtes Sega fournis avec Jo Engine pour que GCC les accepte |

### Installer

Clone le dépôt dans le dossier des skills de ton assistant. Garde `saturn-dev` comme nom de dossier.

| Assistant | Commande |
|---|---|
| OpenAI Codex, Gemini CLI, GitHub Copilot | `git clone https://github.com/eastchild/saturn-dev-skill ~/.agents/skills/saturn-dev` |
| Claude Code | `git clone https://github.com/eastchild/saturn-dev-skill ~/.claude/skills/saturn-dev` |

Pour un seul projet, utilise le même chemin à l'intérieur du projet, sans `~/`. L'assistant se sert ensuite
du skill quand tu parles de développement Saturn.

**Un autre assistant qui sait lire des fichiers :** clone le dépôt où tu veux, puis ajoute cette ligne au
fichier d'instructions de ton projet (souvent `AGENTS.md`) :

```
Pour le développement Sega Saturn, lis d'abord <chemin>/saturn-dev/SKILL.md et suis-le.
```

**Un simple chat, ou un modèle local :** colle ou joins `SKILL.md`, puis seulement la fiche utile du dossier
`references`. `SKILL.md` fait environ 10 Ko et toutes les fiches ensemble environ 45 Ko : avec un petit
contexte, donne une seule fiche à la fois.

### Bon à savoir

- La plupart des mesures viennent de l'émulateur Mednafen. Les fiches disent quand un point n'a pas été
  vérifié sur une vraie console.
- Aucun compilateur, aucune bibliothèque Sega, aucun BIOS et aucune donnée de jeu n'est fourni.

### Licence

MIT : voir [LICENSE](LICENSE). Sega Saturn est une marque de Sega. Ce projet n'est pas lié à
Sega.
