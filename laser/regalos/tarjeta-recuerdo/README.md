# tarjeta-recuerdo

Tarjetas de regalo de 86 x 54 mm para grabar en láser: retrato, datos graciosos, mensaje de la familia y un QR (por ejemplo, a un video).

```sh
python laser/regalos/tarjeta-recuerdo/tarjeta_recuerdo.py --muestras 24                 # hoja para elegir marco
python laser/regalos/tarjeta-recuerdo/tarjeta_recuerdo.py papa.json --seed 7            # MDF
python laser/regalos/tarjeta-recuerdo/tarjeta_recuerdo.py papa.json --seed 7 -m aluminio
```

Copia `ejemplo/papa.json`, cambia los textos y pon la foto junto a él. Los resultados quedan en `salida/`; `lote.json` guarda el seed y las tipografías para repetirla.

| Opción | Qué hace |
|---|---|
| `--seed 7` | El mismo número da siempre el mismo marco. Sin él sale uno al azar y te dice cuál fue |
| `--estilo guia` | Limita el azar: guia, greca, ondas, trenza, flores, rombos o arcos |
| `--fuente X --fuente-reverso Y` | Tipografía instalada o archivo `.ttf`/`.otf`. Sin la segunda, el reverso usa la del frente |
| `--fuentes texto` | Busca entre las instaladas |
| `--ia` | Convierte una foto normal en dibujo con ComfyUI, por medio de `laser-foto-grafito-claude-008 --mini` |
| `-m aluminio` | Para tarjetas negras anodizadas: invierte retrato y QR, y agrega `plantilla.svg` |

## Tipografías

No van en el repo. En Ubuntu: `sudo apt install fonts-crosextra-caladea fonts-inter`. En otros sistemas, copia a `fuentes/` estos archivos: Caladea-Regular.ttf, Caladea-Bold.ttf, Caladea-Italic.ttf e Inter-Medium.otf.

## Grabado

1. Importa `frente.svg` y `frente_foto.png` y céntralos en el mismo punto.
2. Graba el frente. En MDF, corta al final el contorno rojo. El contorno verde es guía y no se graba.
3. Voltea la tarjeta en su mismo hueco, como hoja de libro, y graba `reverso.svg`.
4. Escanea el QR antes de entregarla.

No la uses con PVC: el láser suelta gases tóxicos.
