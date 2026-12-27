# くちげんか＝KUCHIGENKA, Squabble, 斗嘴

[日本語](README.md) | [English](README_EN.md) | [中文](README_CN.md) | [Español](README_ES.md) | [Português](README_PT.md) | Français | [العربية](README_AR.md)

Une application qui lance un même sujet à plusieurs IA et les laisse se chamailler. Elle tient tout entière dans `kuchigenka.py`, le script qui mène le débat. Un voleur de temps.

**Comment ça marche**

1. Tour 0 : chacune répond sans voir les autres réponses.
2. À partir du tour 1 : chacune lit toutes les réponses du tour précédent, puis écrit `KEEP` (maintenir) ou `CHANGE` (changer), avec ses raisons.
3. Toutes les réponses, ainsi que qui a changé d'avis et quand, sont conservées dans un seul fichier Markdown.

Les réponses d'un même tour ne sont pas montrées aux autres participantes. À chaque tour, chaque prompt commence par le texte intégral d'[AGENTS.md](AGENTS.md). AGENTS.md est en japonais ; les prompts du script sont en anglais et demandent de répondre dans la langue de la question.

**Pourquoi se compliquer autant la vie ?**

Pour éviter l'ancrage : le premier nombre ou la première opinion que l'on voit devient une ancre et tire vers elle le jugement qui suit. Dans une expérience, on montrait aux gens une roue de la fortune avant de leur demander quel pourcentage des États membres de l'ONU sont africains. La réponse médiane était de 25 % chez ceux qui avaient vu 10, et de 45 % chez ceux qui avaient vu 65 ([Tversky & Kahneman, 1974](https://doi.org/10.1126/science.185.4157.1124)).

Cela arrive aussi aux IA, et une étude rapporte que des remèdes simples, comme demander au modèle d'ignorer l'indice, n'ont pas suffi ([Lou & Sun, 2024](https://arxiv.org/abs/2412.06593)). Nous ne nous contentons donc pas de leur demander de ne pas se laisser influencer : nous leur cachons les réponses du même tour. Les réponses du tour précédent et AGENTS.md peuvent tout de même les influencer. Nous n'avons pas mesuré à quel point cela réduit l'ancrage.

**Exemples**

- [une chamaillerie à quatre : « La guerre Kinoko–Takenoko »](https://claude.ai/artifact/MdbkSamtGJza1RuE57k54f), la grande querelle japonaise entre deux friandises au chocolat : celles en forme de champignon contre celles en forme de pousse de bambou (texte intégral du tour 0 et de deux autres tours ; désolé, c'est en japonais ; クロ = Claude, ジェム = Gemini, チャッピー = ChatGPT, クエ = Qwen)
- [une chamaillerie à quatre : « À votre avis, qu'est-ce que l'"ADN" d'un robot IA ? »](https://claude.ai/artifact/9tedoUGmkmtKb7VoqeCEN3) (texte intégral du tour 0 et de deux autres tours ; en japonais également)
- [une chamaillerie à quatre : « Deux robots IA se rencontrent et se marient : qu'est-ce que ça veut dire ? »](https://claude.ai/artifact/HEvRDpixH69Uri2LLkvrCC) (texte intégral du tour 0 et de deux autres tours ; en japonais également)
- [un duel de mangas à deux : « Qu'est-ce qui compte le plus dans un manga : le dessin ou l'histoire ? »](https://claude.ai/artifact/8RiUcUXunaGRWZcyxhTSkX) (six mangas dessinés par Claude et Gemini, et le texte intégral de leurs arguments ; en japonais également)

**Participantes**

| Nom | Prérequis |
|---|---|
| `claude` | Claude Code CLI (`claude`), connecté à un compte, et `bwrap` |
| `gemini` | Antigravity CLI (`agy`), connecté à un compte |
| `chatgpt` | Codex CLI (`codex`), connecté à un compte |
| une IA locale (facultatif, une seule) | `llama-server`, de llama.cpp, et un modèle GGUF qu'il peut faire tourner |

**IA locale**

Vous pouvez ajouter une IA locale, celle que vous voulez. La seule dépendance est `llama-server`, de [llama.cpp](https://github.com/ggml-org/llama.cpp).

1. Procurez-vous `llama-server` (une version récente qui possède l'option `-lzm`). Si vous le compilez vous-même, installez d'abord `libssl-dev` (sous Ubuntu ; sans lui, le résultat ne peut pas télécharger de modèles).
2. Sur [Hugging Face](https://huggingface.co/models?library=gguf), choisissez un dépôt qui contient des fichiers GGUF, d'une taille qui tient dans la mémoire de votre PC.
3. Lancez le script avec `--local <propriétaire>/<dépôt>:<quantification>`. Si le modèle n'est pas encore sur votre PC, il est téléchargé sans demander confirmation (30,9 Go pour l'exemple ci-dessous).

```bash
python kuchigenka.py question.md --local unsloth/Qwen4-35B-A3B-GGUF:UD-Q3_K_XL --local-args="--reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 --presence-penalty 1.5"
```

Nous avons aussi essayé `third-intelligence/edama-petit-0.1-31b-a3b-gguf:Q4_0` et le petit `unsloth/Qwen3.5-4B-GGUF:Q4_K_M`. `--local` accepte aussi un fichier `.gguf` présent sur votre PC, ou l'URL d'un `llama-server` en cours d'exécution. Si `llama-server` n'est pas dans le PATH, indiquez son emplacement avec `--llama-server`.

Si le journal affiche `(cut off: …)` ou `(no reply: … 400 …)`, la taille du contexte est peut-être insuffisante. Augmentez-la, par exemple avec `--local-args="-c 65536"` (32768 par défaut).

**Utilisation**

```bash
python kuchigenka.py question.md --n-rounds 2
```

Écrivez votre question dans `question.md`. Par défaut, elles sont trois : `claude`, `gemini` et `chatgpt`. Pour n'en garder que certaines : `--only claude gemini`. Pour ajouter une IA locale : `--local`. Le niveau de raisonnement de ChatGPT est `high` par défaut (modifiable avec `--chatgpt-effort`).

**Quand vous demandez des dessins**

Les dessins restent dans les dossiers de travail, et toutes reçoivent leurs chemins au tour suivant (l'IA locale ne peut pas les voir). Dessiner prend du temps : portez la limite à environ `--timeout 1200`. Claude dessine en SVG ; si vous avez un `ffmpeg` compilé avec librsvg, il convertit ses propres dessins en PNG et les vérifie avant de répondre.

**Mises en garde**

- Le téléchargement automatique avec `--local` n'a été vérifié qu'avec Qwen3.5-4B (2026-12-24).
- L'ensemble n'a été essayé que sur un seul PC sous Linux : Intel Lunar Lake (Core Ultra 7 258V) avec 32 Go de mémoire (2026-12-24).
- Une IA locale vide la batterie extrêmement vite. Sur un ordinateur portable, nous recommandons de le brancher.
- Les participantes peuvent lire les fichiers de votre PC et exécuter des commandes. Seules des choses comme les réponses du même tour leur sont cachées ; cela ne protège pas le reste de votre PC.

Licence : [Apache 2.0](LICENSE)
