"""GUI - Blackjack display and controls."""

import threading
import tkinter as tk
from tkinter import font as tkfont

try:
    import cv2
    from PIL import Image, ImageTk
except ImportError:
    cv2 = None
    Image = None
    ImageTk = None

from .card_readers import YOLOCardReader
from .card_utils import card_value, hand_total, is_soft
from .constants import (
    BG,
    BTN_DBL,
    BTN_DEAL,
    BTN_HIT,
    BTN_SPLIT,
    BTN_STAND,
    BTN_TEXT,
    CARD_BDR,
    CARD_BG,
    DARK,
    FELT,
    GOLD,
    RED_SUITS,
    TEXT_MAIN,
    TEXT_MUTED,
)


class BlackjackGUI:
    """Blackjack GUI using Tkinter."""

    def __init__(self, root, game, yolo_mode):
        self.root = root
        self.game = game
        self.yolo_mode = yolo_mode
        self._pulse_step = 0
        self._last_event = ""
        self._action_busy = False

        root.title("Casino Vision Trainer - Blackjack")
        root.configure(bg=BG)
        root.resizable(True, True)
        root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_fonts()
        self._build_layout()
        self._refresh()
        self._pulse_active_hand()

        if yolo_mode:
            self._update_preview()

    def _build_fonts(self):
        self.f_title = tkfont.Font(family="Georgia", size=18, weight="bold")
        self.f_label = tkfont.Font(family="Helvetica", size=10, weight="bold")
        self.f_card = tkfont.Font(family="Georgia", size=25, weight="bold")
        self.f_card_s = tkfont.Font(family="Georgia", size=13)
        self.f_btn = tkfont.Font(family="Helvetica", size=12, weight="bold")
        self.f_msg = tkfont.Font(family="Georgia", size=14, weight="bold")
        self.f_tip = tkfont.Font(family="Helvetica", size=11, slant="italic")
        self.f_total = tkfont.Font(family="Helvetica", size=12, weight="bold")
        self.f_bal = tkfont.Font(family="Georgia", size=13, weight="bold")
        self.f_mode = tkfont.Font(family="Helvetica", size=9)

    def _build_layout(self):
        pad = 16

        top = tk.Frame(self.root, bg=DARK, padx=pad, pady=8)
        top.pack(fill="x")
        tk.Label(top, text="Casino Vision Trainer", font=self.f_title, bg=DARK, fg=GOLD).pack(side="left")

        mode_txt = "Kamera + YOLO" if self.yolo_mode else "Simuleret tilstand"
        mode_color = "#2ecc71" if self.yolo_mode else TEXT_MUTED
        tk.Label(top, text=mode_txt, font=self.f_mode, bg=DARK, fg=mode_color).pack(side="left", padx=16)

        self.lbl_bal = tk.Label(top, text="Saldo: 0", font=self.f_bal, bg=DARK, fg=TEXT_MAIN)
        self.lbl_bal.pack(side="right")
        self.lbl_round = tk.Label(top, text="Runde 0", font=self.f_label, bg=DARK, fg=TEXT_MUTED)
        self.lbl_round.pack(side="right", padx=20)

        table = tk.Frame(self.root, bg=FELT, padx=pad, pady=pad)
        table.pack(fill="both", expand=True)

        dealer_band = tk.Frame(table, bg=FELT)
        dealer_band.pack(fill="x")
        tk.Label(dealer_band, text="DEALER", font=self.f_label, bg=FELT, fg=TEXT_MUTED).pack(anchor="w")
        self.dealer_frame = tk.Frame(dealer_band, bg=FELT)
        self.dealer_frame.pack(anchor="w", pady=(5, 0))
        self.lbl_dealer_total = tk.Label(dealer_band, text="", font=self.f_total, bg=FELT, fg=TEXT_MUTED)
        self.lbl_dealer_total.pack(anchor="w", pady=(3, 8))

        tk.Frame(table, bg="#1a6b40", height=2).pack(fill="x", pady=8)

        player_band = tk.Frame(table, bg=FELT)
        player_band.pack(fill="both", expand=True)
        self.player_header = tk.Label(player_band, text="DINE HAENDER", font=self.f_label, bg=FELT, fg=TEXT_MUTED)
        self.player_header.pack(anchor="w")
        self.player_hands_frame = tk.Frame(player_band, bg=FELT)
        self.player_hands_frame.pack(fill="x", pady=(5, 0))
        self.lbl_player_total = tk.Label(player_band, text="", font=self.f_total, bg=FELT, fg=TEXT_MAIN)
        self.lbl_player_total.pack(anchor="w", pady=(5, 4))

        self.lbl_msg = tk.Label(player_band, text="", font=self.f_msg, bg=FELT, fg=GOLD)
        self.lbl_msg.pack(pady=4)
        self.lbl_tip = tk.Label(player_band, text="", font=self.f_tip, bg=FELT, fg=TEXT_MUTED)
        self.lbl_tip.pack(pady=2)

        input_dock = tk.Frame(self.root, bg=DARK, padx=pad, pady=10)
        input_dock.pack(fill="x")

        if self.yolo_mode:
            camera_panel = tk.Frame(input_dock, bg=DARK)
            camera_panel.pack(side="left", fill="x", expand=True)
            tk.Label(camera_panel, text="KAMERA INPUT", font=self.f_label, bg=DARK, fg=TEXT_MUTED).pack(anchor="w")
            self.cam_label = tk.Label(camera_panel, bg="#030b06", width=480, height=165)
            self.cam_label.pack(anchor="w", pady=(4, 4))
            self.detected_frame = tk.Frame(camera_panel, bg=DARK)
            self.detected_frame.pack(anchor="w")
            self.lbl_camera_hint = tk.Label(
                camera_panel,
                text="Deal: laeg 2 spillerkort. Efter hit/double/split: fjern de gamle og laeg kun det nye kort.",
                font=self.f_mode,
                bg=DARK,
                fg=TEXT_MUTED,
            )
            self.lbl_camera_hint.pack(anchor="w", pady=(5, 0))
        else:
            self.cam_label = None
            self.detected_frame = None

        controls = tk.Frame(input_dock, bg=DARK)
        controls.pack(side="right", padx=(16, 0))
        bet_row = tk.Frame(controls, bg=DARK)
        bet_row.pack(anchor="e", pady=(0, 10))
        tk.Label(bet_row, text="Indsats:", font=self.f_label, bg=DARK, fg=TEXT_MUTED).pack(side="left", padx=(0, 6))
        self.bet_var = tk.StringVar(value="10")
        self.bet_entry = tk.Entry(
            bet_row,
            textvariable=self.bet_var,
            width=6,
            font=self.f_btn,
            bg="#1a2a1a",
            fg=TEXT_MAIN,
            insertbackground=TEXT_MAIN,
            relief="flat",
            bd=4,
        )
        self.bet_entry.pack(side="left")

        chips = tk.Frame(controls, bg=DARK)
        chips.pack(anchor="e", pady=(0, 10))
        for amt in (5, 10, 25, 50):
            tk.Button(
                chips,
                text=f"+{amt}",
                font=self.f_label,
                bg="#1e3a1e",
                fg=TEXT_MUTED,
                relief="flat",
                bd=0,
                padx=6,
                command=lambda a=amt: self._add_bet(a),
            ).pack(side="left", padx=2)

        btnf = tk.Frame(controls, bg=DARK)
        btnf.pack(anchor="e")
        self.btn_deal = self._btn(btnf, "Deal", BTN_DEAL, self._deal)
        self.btn_hit = self._btn(btnf, "Hit", BTN_HIT, self._hit)
        self.btn_stand = self._btn(btnf, "Stand", BTN_STAND, self._stand)
        self.btn_dbl = self._btn(btnf, "Double", BTN_DBL, self._double)
        self.btn_split = self._btn(btnf, "Split", BTN_SPLIT, self._split)
        for button in (self.btn_deal, self.btn_hit, self.btn_stand, self.btn_dbl, self.btn_split):
            button.pack(side="left", padx=4)

    def _btn(self, parent, text, color, cmd):
        return tk.Button(
            parent,
            text=text,
            font=self.f_btn,
            bg=color,
            fg=BTN_TEXT,
            relief="flat",
            padx=15,
            pady=7,
            cursor="hand2",
            activebackground=color,
            activeforeground=BTN_TEXT,
            command=cmd,
        )

    def _add_bet(self, amount):
        try:
            current = int(self.bet_var.get())
        except ValueError:
            current = 0
        self.bet_var.set(str(current + amount))

    def _update_preview(self):
        if not self.yolo_mode:
            return
        try:
            if cv2 is None or Image is None or ImageTk is None:
                return
            frame = self.game.reader.get_frame()
            if frame is not None:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame).resize((480, 165))
                photo = ImageTk.PhotoImage(img)
                self.cam_label.configure(image=photo)
                self.cam_label.image = photo
            self._render_detected_cards()
        except Exception:
            pass
        self.root.after(80, self._update_preview)

    def _clear_frame(self, frame):
        for widget in frame.winfo_children():
            widget.destroy()

    def _draw_card(self, parent, rank, suit, hidden=False, compact=False, highlight=False):
        width = 58 if compact else 72
        height = 80 if compact else 100
        bg = CARD_BG if not hidden else "#2a5a3a"
        border = GOLD if highlight else CARD_BDR
        frame = tk.Frame(
            parent,
            bg=bg,
            bd=1,
            relief="solid",
            highlightbackground=border,
            highlightcolor=border,
            highlightthickness=2 if highlight else 1,
            width=width,
            height=height,
        )
        frame.pack_propagate(False)
        frame.pack(side="left", padx=4, pady=3)

        if hidden:
            tk.Label(frame, text="?", font=self.f_card, bg="#2a5a3a", fg="#1a4a2a").pack(expand=True)
            return frame

        color = "#c0392b" if suit in RED_SUITS else "#1a1a1a"
        small_font = self.f_mode if compact else self.f_card_s
        big_font = self.f_total if compact else self.f_card
        tk.Label(frame, text=rank, font=small_font, bg=bg, fg=color).place(x=4, y=2)
        tk.Label(frame, text=suit, font=small_font, bg=bg, fg=color).place(x=4, y=18)
        tk.Label(frame, text=rank + suit, font=big_font, bg=bg, fg=color).pack(expand=True)
        return frame

    def _render_hand_cards(self, parent, hand, hide_second=False, compact=False, highlight_last=False):
        for idx, (rank, suit) in enumerate(hand):
            self._draw_card(parent, rank, suit, hidden=(hide_second and idx == 1), compact=compact, highlight=highlight_last and idx == len(hand) - 1)

    def _render_player_hands(self):
        self._clear_frame(self.player_hands_frame)
        g = self.game
        if not g.player_hands:
            return

        for idx, hand in enumerate(g.player_hands):
            active = g.phase == "player" and idx == g.active_hand_index
            done = idx < len(g.hand_done) and g.hand_done[idx]
            result = g.hand_results[idx] if idx < len(g.hand_results) else None
            border = GOLD if active else "#1a6b40"
            bg = "#116f3b" if active else FELT
            if done and result is not None and result < 0:
                bg = "#6f2a22"
            elif done and result is not None and result >= 0:
                bg = "#17623a"

            box = tk.Frame(
                self.player_hands_frame,
                bg=bg,
                padx=9,
                pady=8,
                highlightbackground=border,
                highlightthickness=2 if active else 1,
            )
            box.pack(side="left", padx=(0, 10), pady=3)
            label = f"Haand {idx + 1}"
            if active:
                label += " - aktiv"
            if idx < len(g.hand_bets):
                label += f" | bet {g.hand_bets[idx]}"
            tk.Label(box, text=label, font=self.f_label, bg=bg, fg=TEXT_MAIN if active else TEXT_MUTED).pack(anchor="w")
            cards = tk.Frame(box, bg=bg)
            cards.pack(anchor="w")
            self._render_hand_cards(cards, hand, highlight_last=(g.last_event in {"hit", "double"} and active))
            total = hand_total(hand) if hand else 0
            soft = " soft" if hand and is_soft(hand) else ""
            total_text = f"Total: {total}{soft}"
            if result is not None:
                total_text += f" | {result:+d}"
            tk.Label(box, text=total_text, font=self.f_total, bg=bg, fg=TEXT_MAIN).pack(anchor="w")

    def _render_detected_cards(self):
        if self.detected_frame is None or not isinstance(self.game.reader, YOLOCardReader):
            return
        self._clear_frame(self.detected_frame)
        detections = getattr(self.game.reader, "_last_detections", [])
        tk.Label(self.detected_frame, text="Set af YOLO:", font=self.f_mode, bg=DARK, fg=TEXT_MUTED).pack(side="left", padx=(0, 6))
        if not detections:
            tk.Label(self.detected_frame, text="ingen kort endnu", font=self.f_mode, bg=DARK, fg=TEXT_MUTED).pack(side="left")
            return
        for card in detections[:6]:
            self._draw_card(self.detected_frame, card[0], card[1], compact=True)

    def _refresh(self):
        g = self.game
        phase = g.phase

        self.lbl_bal.config(text=f"Saldo: {g.balance:+d}", fg=GOLD if g.balance >= 0 else "#e74c3c")
        self.lbl_round.config(text=f"Runde {g.round}")

        hide_dealer = phase == "player"
        self._clear_frame(self.dealer_frame)
        self._render_hand_cards(self.dealer_frame, g.dealer_hand, hide_second=hide_dealer)
        self._render_player_hands()

        if g.dealer_hand:
            if hide_dealer:
                self.lbl_dealer_total.config(text=f"Synlig: {card_value(g.dealer_hand[0][0])}")
            else:
                self.lbl_dealer_total.config(text=f"Total: {hand_total(g.dealer_hand)}")
        else:
            self.lbl_dealer_total.config(text="")

        if g.player_hand:
            pt = hand_total(g.player_hand)
            soft = " (soft)" if is_soft(g.player_hand) else ""
            hand_count = len(g.player_hands)
            prefix = f"Aktiv haand {g.active_hand_index + 1}/{hand_count}: " if hand_count > 1 and phase == "player" else ""
            self.lbl_player_total.config(text=f"{prefix}Total: {pt}{soft}", fg="#e74c3c" if pt > 21 else TEXT_MAIN)
        else:
            self.lbl_player_total.config(text="")

        self.lbl_msg.config(text=g.message)
        self._flash_event_if_needed()

        if phase == "player" and g.player_hand:
            _, label = g.get_recommendation()
            self.lbl_tip.config(text=f"Basic strategy: {label}")
        elif phase == "waiting":
            tip = "Laeg 2 spillerkort i kameraet..." if self.yolo_mode else "Deler kort..."
            self.lbl_tip.config(text=tip)
        elif phase == "result":
            self.lbl_tip.config(text="Tryk Deal for naeste runde.")
        else:
            self.lbl_tip.config(text="")

        is_bet = phase == "bet"
        is_player = phase == "player"
        is_result = phase == "result"
        self.btn_deal.config(state="normal" if (is_bet or is_result) else "disabled")
        action_state = "normal" if (is_player and not self._action_busy) else "disabled"
        self.btn_hit.config(state=action_state)
        self.btn_stand.config(state="normal" if (action_state == "normal" and g.can_stand()) else "disabled")
        self.btn_dbl.config(state="normal" if (action_state == "normal" and g.can_double()) else "disabled")
        self.btn_split.config(state="normal" if (action_state == "normal" and g.can_split()) else "disabled")
        self.bet_entry.config(state="normal" if (is_bet or is_result) else "disabled")

    def _flash_event_if_needed(self):
        event = self.game.last_event
        if not event or event == self._last_event:
            return
        self._last_event = event
        original = self.lbl_msg.cget("fg")
        self.lbl_msg.config(fg="#ffffff")
        self.root.after(120, lambda: self.lbl_msg.config(fg=GOLD if self.game.phase != "bet" else original))

    def _pulse_active_hand(self):
        self._pulse_step = (self._pulse_step + 1) % 24
        if self.game.phase == "player":
            color = GOLD if self._pulse_step < 12 else "#e7d27a"
            self.player_header.config(fg=color)
        else:
            self.player_header.config(fg=TEXT_MUTED)
        self.root.after(260, self._pulse_active_hand)

    def _deal(self):
        try:
            bet = int(self.bet_var.get())
            if bet <= 0:
                raise ValueError
        except ValueError:
            self.lbl_msg.config(text="Ugyldig indsats.", fg="#e74c3c")
            return

        self.btn_deal.config(state="disabled")
        self.game.phase = "waiting"
        self._refresh()

        def _run():
            try:
                self.game.start_round(bet)
            except Exception as e:
                self.game.phase = "bet"
                self.game.message = str(e)
            self.root.after(0, self._refresh)

        threading.Thread(target=_run, daemon=True).start()

    def _hit(self):
        self._run_game_action(self.game.action_hit, "Scanner hit-kort...")

    def _stand(self):
        self._run_game_action(self.game.action_stand, "Staar...")

    def _double(self):
        self._run_game_action(self.game.action_double, "Scanner double-kort...")

    def _split(self):
        self._run_game_action(self.game.action_split, "Splitter haanden...")

    def _run_game_action(self, action, waiting_message):
        self._action_busy = True
        self.game.message = waiting_message
        self._refresh()

        def _run():
            try:
                action()
            except Exception as e:
                self.game.restore_player_input()
                self.game.message = str(e)
            self.root.after(0, self._finish_game_action)

        threading.Thread(target=_run, daemon=True).start()

    def _finish_game_action(self):
        self._action_busy = False
        self._refresh()

    def _on_close(self):
        self.game.reader.release()
        self.root.destroy()
