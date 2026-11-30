# tools

`gen_schemes.py` — генератор чертежей из **единой модели размеров** (блок `M` в начале файла).

```bash
python3 tools/gen_schemes.py          # → docs/img/*.svg
```

PNG для документации получены из SVG с помощью `sharp` (или ImageMagick / Inkscape):

```bash
npx sharp-cli ...                     # либо
convert -density 170 docs/img/fig1_side.svg -resize 1500x docs/img/fig1_side.png
```

**Правило:** менять размеры только в блоке `M`; после этого перегенерировать SVG/PNG
и сверить числа в `docs/layout.md` и `docs/kinematics.md`.
