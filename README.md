# Casino Vision Trainer — Blackjack med AI Kortgenkendelse

Et Blackjack-spil, der bruger **YOLOv8 computervision** til at genkende fysiske spillekort via webcam i realtid.

## 🎮 Hvad er det?

**Casino Vision Trainer** er en interaktiv Blackjack-træner med live kamerafeed og AI-styret kortdetektering. Spillet:
- Detekterer kort fra din webcam ved hjælp af trænet YOLO-model
- Giver Basic Strategy-tips for hver hånd
- Holder styr på saldo og runder
- Kræver **både** kamera og trænet model for at køre

```
┌─────────────────┐
│   Spillekort    │
└────────┬────────┘
         │ (webcam)
         ▼
    ┌─────────────────────────────────────┐
    │  YOLO-model detekterer kortene      │
    │  (rank_suit, fx "K_spades", "7_h")  │
    └────────┬────────────────────────────┘
             │
             ▼
    ┌─────────────────────────────────────┐
    │  Blackjack Logic                    │
    │  • Beregner hånd-total              │
    │  • Giver Basic Strategy             │
    │  • Viser dealer's åbne kort         │
    └────────┬────────────────────────────┘
             │
             ▼
    ┌─────────────────────────────────────┐
    │  Tkinter GUI                        │
    │  • Live kamera preview              │
    │  • Buttons: Deal, Hit, Stand, etc   │
    │  • Saldo tracking                   │
    └─────────────────────────────────────┘
```

---

## 📋 System Krav

- **OS**: Windows 10/11 (eller Windows Server)
- **Python**: 3.8 eller nyere
- **Webcam**: USB webcam eller intern kamera
- **GPU** (valgfrit): CUDA for hurtigere YOLO-inferens
- **RAM**: Minimum 4GB (8GB+ anbefalet)
- **Disk**: ~500MB (venv + dependencies)

### Hardware Kompatibilitet
- ✅ USB-webcam (HD 720P/1080P, f.eks. Logitech C270)
- ✅ Intern HP/Dell/Lenovo kamera
- ✅ Streaming kamera (test først med `debug_yolo.py`)
- ⚠️ Kræver **god belysning** for optimal kortgenkendelse

---

## 🚀 Installation & Setup

### 1. Klon eller Download Projektet

```bash
# Download som ZIP eller via Git
git clone <url-til-repo>
cd casino-vision-trainer
```

### 2. Opret Python Virtual Environment

```bash
# Windows
python -m venv venv

# Aktivér miljøet
venv\Scripts\activate

# Du burde se (venv) i prompten
(venv) PS C:\...\casino-vision-trainer>
```

### 3. Installer Dependencies

```bash
# Upgrade pip først
pip install --upgrade pip

# Installer alle krævet packages
pip install -r requirements.txt
```

**Hvad installeres:**
- `opencv-python` (4.8+) — Kameraadgang & billedebehandling
- `ultralytics` (8.0+) — YOLOv8 modeller & inferens
- `pillow` — Billedemanipulation til GUI
- `tkinter` — GUI framework (medfølger Python på Windows)

### 4. Tjek Kamera Forbindelse

```bash
python debug_yolo.py
```

Dette vil:
- ✅ Åbne kamera preview
- ✅ Vise detekterede kort (hvis model findes)
- ✅ Afsluttes med `Q` eller `ESC`

---

## 📦 Projektstruktur

```
casino-vision-trainer/
├── casino_vision_trainer.py    ← HOVED-SPIL (start her!)
├── debug_yolo.py               ← Debug-værktøj (test YOLO)
├── requirements.txt            ← Dependencies
├── README.md                   ← Denne fil
│
├── src/
│   ├── __init__.py
│   ├── constants.py            ← Farver, kort-data, configs
│   ├── card_utils.py           ← Kort-matematik (total, soft, pairs)
│   ├── card_readers.py         ← YOLO + Simulated readers
│   ├── game.py                 ← Blackjack logic + Basic Strategy
│   └── gui.py                  ← Tkinter GUI
│
├── scripts/
│   └── annotate_cards.py       ← Annoterings værktøj (YOLO træning)
│
├── datasets/
│   └── cards/
│       ├── images/
│       │   ├── train/          ← Trænings billeder
│       │   ├── val/            ← Validerings billeder
│       │   └── test/           ← Test billeder
│       ├── labels/             ← YOLO annotationer (.txt)
│       └── data.yaml           ← YOLO dataset konfiguration
│
├── models/
│   └── cards.pt                ← TRÆNET YOLO-MODEL (kræves!)
│
└── venv/                       ← Virtual environment
```

---

## 🎯 Sådan Starter Du Spillet

### Krav Før Start
✅ Virtual environment aktiveret  
✅ USB-webcam tilsluttet og tilgængelig  
✅ `models/cards.pt` findes (trænet YOLO-model)  

### Start Spillet
```bash
# Aktivér venv først
venv\Scripts\activate

# Kør spillet
python casino_vision_trainer.py
```

**Output ved start:**
```
[START] ✓ Kamera fundet på index 0
[START] ✓ Model fundet: models/cards.pt
[START] Initialiserer YOLO-kortlæser...
[START] ✓ YOLO aktiveret.
```

GUI'en åbner med:
- **Venstre side**: Dealer & din hånd, Basic Strategy tips
- **Højre side**: Live kamera preview
- **Bund**: Buttons (Deal, Hit, Stand, Double, Split)

### Fejlfinding ved Start

| Fejl | Løsning |
|------|---------|
| `❌ Intet kamera tilgængeligt på index 0` | Se [Kamera Troubleshooting](#-kamera-troubleshooting) |
| `❌ Ingen model fundet: models/cards.pt` | Se [Model Setup](#-få-en-yolo-model) |
| GUI vises ikke | Prøv at lukke Teams/Discord (de låser kameraet) |

---

## 🤖 Få en YOLO-Model

Du har to muligheder:

### Option A: Brug Tidligere Trænet Model
Hvis du allerede har trænet en model:
```bash
# Kopier modellen til
models/cards.pt
```

Model skal være trænet på kortbilleder med klasser: `rank_suit`  
Eksempel: `2_spades`, `K_hearts`, `A_diamonds`, osv.

### Option B: Træn en Ny Model
1. **Saml data**: Billeder af spillekort i forskellige vinkler/belysning
2. **Annoter med værktøjet**:
   ```bash
   python scripts/annotate_cards.py
   ```
3. **Organiser i YOLO format**:
   ```
   datasets/cards/
   ├── images/
   │   ├── train/
   │   ├── val/
   │   └── test/
   └── labels/  (YOLO annotationer)
   ```
4. **Træn modellen**:
   ```bash
   python -m ultralytics YOLO train model=yolov8n.pt data=datasets/cards/data.yaml epochs=100
   ```

---

## 📷 Kamera Troubleshooting

### Problem: "Intet kamera tilgængeligt"

**Årsag 1: Kameraet er i brug (Teams, Discord, Zoom)**
```bash
# Luk Applications der bruger kameraet
# - Teams
# - Discord
# - Zoom
# - OBS
```

**Årsag 2: Kamera på forkert index**
```bash
# Find kamera index
python debug_yolo.py
# Se hvilken index der viser billeder
```

**Årsag 3: USB-kamera driver mangler**
```bash
# Opdater Windows USB drivers
# eller downlaod fra kamera-producents hjemmeside
```

**Løsning: Ændre kamera index**
```python
# Åbn src/constants.py
CAMERA_INDEX = 0  # Skift til 1, 2, 3 osv

# Test med debug_yolo.py
python debug_yolo.py
```

---

## 🎮 Sådan Spiller Du

### Spilregler (Blackjack)
- **Mål**: Få kortene tættere på 21 end dealeren uden at gå over
- **Bust**: Over 21 tabter automatisk
- **Dealer**: Tegner kort til mindst 17
- **Blackjack**: Ess + 10-værdi kort = 21 på første hånd (1.5x gevinst)

### GUI Knapper

| Knap | Handling |
|------|----------|
| **Deal** | Start ny runde (lav indsats først) |
| **Hit** | Tag et kort mere |
| **Stand** | Stoppe (dealer tegner kort) |
| **Double** | Fordobl indsats + 1 ekstra kort |
| **Split** | Opdel par i 2 hænder (kræver 2 af samme kort) |

### Strategy Tip
Spillet viser **Basic Strategy** anbefaling:
```
Dealer viser: 6
Din hånd: 12

Basic strategy: Hit  ← Følg denne!
```

---

## 🛠️ Debug Værktøjer

### debug_yolo.py — Test YOLO på Live Camera
```bash
python debug_yolo.py
```

**Viser:**
- Live kamera preview
- Detekterede kort (hvis model findes)
- Navn på hvert kort (fx "K_spades")
- Confidence scores

**Exit:** Tryk `Q` eller `ESC`

### annotate_cards.py — Annotér Billeder for Træning
```bash
python scripts/annotate_cards.py
```

**Bruges til:**
- Markere kort på billeder
- Generere YOLO-labels (.txt filer)
- Vælge trænings/validerings/test split

---

## ⚙️ Konfiguration

Alle konstanter ligger i `src/constants.py`:

```python
# Kameraindstillinger
CAMERA_INDEX = 0              # Webkamera index (0, 1, 2, ...)
CONFIDENCE = 0.6              # YOLO confidence threshold (0.0-1.0)
CAPTURE_WAIT = 6.0            # Sekunder til kortdetektering

# Model
MODEL_PATH = "models/cards.pt"

# Kort-data
SUIT_MAP = {...}              # Kortfarver mapping
RANKS = ["2", "3", ..., "K", "A"]
SUITS = ["♠", "♥", "♦", "♣"]

# GUI Farver
BG = "#0a5c2e"                # Baggrund (grøn felt)
FELT = "#0d7a3e"              # Felt farve
TEXT_MAIN = "#f0e6c8"          # Hoved tekst (beige)
GOLD = "#f0c040"               # Vigtig tekst
```

### Tuning Tips
- **Lav confidence** (0.4-0.5): Mere detektioner, flere falske positive
- **Høj confidence** (0.7-0.9): Færre detektioner, højere præcision
- **Øg CAPTURE_WAIT**: Mere tid til YOLO = bedre detektering (langsommere spil)

---

## 📚 Kodestruktur

### Moduler Oversigt

**`constants.py`**
- Globale konstanter (farver, kort-data, stier)
- Importeres af alle moduler

**`card_utils.py`**
- `card_value(rank)` — værdi af kort
- `hand_total(hand)` — hånd total
- `is_soft(hand)` — soft hånd (blødt es)?
- `is_pair(hand)` — er det et par?

**`card_readers.py`**
- `CardReader` (abstract base class)
- `YOLOCardReader` — læser fra webcam + YOLO
- `SimulatedCardReader` — tilfældige kort (til test)

**`game.py`**
- `BasicStrategy` — klassisk Blackjack strategi
- `BlackjackGame` — spillogik & staten

**`gui.py`**
- `BlackjackGUI` — Tkinter interface
- Renderet kort, buttons, camera preview

**`casino_vision_trainer.py`**
- Hoved entry point
- Initialisering & fejlhåndtering

---

## 🐛 Fælles Problemer

### "ModuleNotFoundError: No module named 'ultralytics'"
```bash
# Installer dependencies
pip install -r requirements.txt

# Eller direkte
pip install ultralytics opencv-python
```

### "cv2.error: (-215:Assertion failed) scn == 3 || scn == 4"
- **Årsag**: Kamerabildet er tomt eller in wrong format
- **Løsning**: Check belysning, kamera forbindelse, test med `debug_yolo.py`

### "YOLO Intet kort detekteret"
- **Årsag 1**: Model er ikke godt trænet
- **Løsag 2**: Kortene er langt væk eller i skygge
- **Løsning**: Træn bedre model med mere data, forbedre belysning

### GUI fryseri ved Deal/Hit
- **Årsag**: YOLO-inferens tager tid
- **Løsning**: Gør CAPTURE_WAIT mindre eller brug GPU (CUDA)

---

## 🎓 Lær Mere

- **YOLOv8**: https://docs.ultralytics.com/
- **OpenCV**: https://docs.opencv.org/
- **Blackjack Strategy**: https://www.blackjackinfo.com/basic-strategy/
- **Tkinter**: https://docs.python.org/3/library/tkinter.html

---

## 📝 requirements.txt

```
opencv-python==4.8.1.78
ultralytics==8.0.231
pillow==10.1.0
PyYAML==6.0.1
numpy==1.24.3
```

---

## 🚨 Vigtig Info

⚠️ **Kræver både Kamera og Model**
- Spillet vil **lukke** hvis kamera eller model mangler
- Der er ingen fallback til simuleret mode
- Tjek `debug_yolo.py` først!

⚠️ **Belysning er vigtig**
- YOLO detektering afhænger af god belysning
- Test med kort i naturligt lys eller LED-lampe
- Undgå stærkt baggrundslys

⚠️ **Kortformat**
- Model skal være trænet på `rank_suit` format
- Eksempel: `K_spades`, `A_hearts`, `7_diamonds`

---

## 💡 Tips & Tricks

### Bedre YOLO Detektering
1. **Godt lys**: Naturligt eller LED lys
2. **Kort afstand**: 30-60 cm fra kamera
3. **Flat vinkel**: Hold kort fladt mod kamera
4. **Rene kort**: Brug almindelige spillekort uden slitage
5. **Træn bedre**: Mere træningsdata = bedre model

### Speedup
- Brug GPU: `pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118`
- Sænk resolution: Ændrer `CAPTURE_WAIT` i constants.py
- Menor model: Skifte fra `yolov8n.pt` til `yolov8s.pt` til større

---

## 📞 Support

Hvis noget ikke virker:

1. **Tjek fejlbesked** — er det kamera eller model?
2. **Test debug tools** — `python debug_yolo.py`
3. **Tjek logs** — søg efter `[ERROR]` og `[START]` output
4. **Restart**: Lukke Teams/Discord og genstart spillet

---

**Held og lykke med spillet! 🎲♠️♥️**
