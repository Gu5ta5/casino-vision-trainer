"""Game logic - Blackjack rules and strategy."""

from .card_utils import card_value, hand_total, is_pair, is_soft
from .card_readers import CardReader, SimulatedCardReader, YOLOCardReader


class BasicStrategy:
    """Basic blackjack strategy recommendations."""

    _HARD = {
        8: "HHHHHHHHHH",
        9: "HDDDDHHHHH",
        10: "DDDDDDDDHH",
        11: "DDDDDDDDDH",
        12: "HHSSSHHHHH",
        13: "SSSSSHHHHH",
        14: "SSSSSHHHHH",
        15: "SSSSSHHHHH",
        16: "SSSSSHHHHH",
        17: "SSSSSSSSSS",
    }
    _SOFT = {
        13: "HHHDDHHHHH",
        14: "HHHDDHHHHH",
        15: "HHDDDHHHHH",
        16: "HHDDDHHHHH",
        17: "HDDDDHHHHH",
        18: "SDDDDSSHHH",
        19: "SSSSSSSSSS",
    }
    _PAIRS = {
        2: "PPPPPPHHHH",
        3: "PPPPPPHHHH",
        4: "HHHPPHHHHH",
        5: "DDDDDDDDHH",
        6: "PPPPPHHHHH",
        7: "PPPPPPHHHH",
        8: "PPPPPPPPPP",
        9: "PPPPPSPPSS",
        10: "SSSSSSSSSS",
        11: "PPPPPPPPPP",
    }
    _DI = {"2": 0, "3": 1, "4": 2, "5": 3, "6": 4, "7": 5, "8": 6, "9": 7, "10": 8, "J": 8, "Q": 8, "K": 8, "A": 9}
    _LABEL = {"H": "Hit", "S": "Stand", "D": "Double Down", "P": "Split"}

    @classmethod
    def recommend(cls, hand, dealer_rank):
        if not hand:
            return "H", "Hit"
        if len(hand) == 1:
            return "H", "Hit"

        col = cls._DI.get(dealer_rank, 8)
        total = hand_total(hand)
        if is_pair(hand):
            pv = card_value(hand[0][0])
            row = cls._PAIRS.get(pv, "")
            if row and col < len(row):
                c = row[col]
                return c, cls._LABEL[c]
        if is_soft(hand):
            row = cls._SOFT.get(total, "")
            if row and col < len(row):
                c = row[col]
                return c, cls._LABEL[c]
        if total <= 7:
            return "H", "Hit"
        if total >= 17:
            return "S", "Stand"
        row = cls._HARD.get(max(8, min(total, 17)), "HHHHHHHHHH")
        c = row[col]
        return c, cls._LABEL[c]


class BlackjackGame:
    """Blackjack game logic with support for split player hands."""

    def __init__(self, reader: CardReader):
        self.reader = reader
        self.dealer_reader = SimulatedCardReader()
        self.balance = 0
        self.round = 0
        self.player_hands = []
        self.hand_bets = []
        self.hand_done = []
        self.hand_results = []
        self.active_hand_index = 0
        self.dealer_hand = []
        self.bet = 0
        self.phase = "bet"
        self.message = ""
        self.result_delta = 0
        self.last_event = ""

    @property
    def player_hand(self):
        if not self.player_hands:
            return []
        return self.player_hands[self.active_hand_index]

    @player_hand.setter
    def player_hand(self, hand):
        if self.player_hands:
            self.player_hands[self.active_hand_index] = hand
        else:
            self.player_hands = [hand]

    def start_round(self, bet):
        if isinstance(self.reader, YOLOCardReader):
            self.reader.reset_round()
        self.dealer_reader = SimulatedCardReader()

        self.round += 1
        self.bet = bet
        self.result_delta = 0
        self.message = ""
        self.last_event = "deal"
        self.phase = "waiting"
        self.active_hand_index = 0

        if isinstance(self.reader, YOLOCardReader):
            player_hand = self.reader.read_player_hand(2)
        else:
            player_hand = self.reader.read_cards(2)

        self.player_hands = [player_hand]
        self.hand_bets = [bet]
        self.hand_done = [False]
        self.hand_results = [None]
        self.dealer_hand = self.dealer_reader.read_cards(2)

        if hand_total(player_hand) == 21:
            self.hand_done[0] = True
            self._dealer_phase()
        else:
            self.phase = "player"
            self.message = "Spil haand 1."

    def can_double(self):
        return self.phase == "player" and len(self.player_hand) == 2 and not self.hand_done[self.active_hand_index]

    def can_split(self):
        return (
            self.phase == "player"
            and len(self.player_hand) == 2
            and is_pair(self.player_hand)
            and len(self.player_hands) < 4
            and not self.hand_done[self.active_hand_index]
        )

    def can_stand(self):
        return self.phase == "player" and len(self.player_hand) >= 2 and not self.hand_done[self.active_hand_index]

    def action_hit(self):
        self._require_player_phase()
        self.player_hand.append(self._read_player_card())
        self.last_event = "hit"
        total = hand_total(self.player_hand)
        if total > 21:
            self._settle_active_bust()
            self.message = f"Haand {self.active_hand_index + 1} bust."
            self._advance_after_hand()
        elif total == 21:
            self.hand_done[self.active_hand_index] = True
            self.message = f"Haand {self.active_hand_index + 1} staar paa 21."
            self._advance_after_hand()
        else:
            self.phase = "player"
            self.message = f"Haand {self.active_hand_index + 1}: hit eller stand."

    def action_stand(self):
        self._require_player_phase()
        if not self.can_stand():
            raise RuntimeError("Laeg et nyt kort paa den aktive split-haand foer du staar.")
        self.hand_done[self.active_hand_index] = True
        self.last_event = "stand"
        self.message = f"Haand {self.active_hand_index + 1} staar."
        self._advance_after_hand()

    def action_double(self):
        self._require_player_phase()
        self.hand_bets[self.active_hand_index] *= 2
        self.player_hand.append(self._read_player_card())
        self.last_event = "double"
        if hand_total(self.player_hand) > 21:
            self._settle_active_bust()
            self.message = f"Haand {self.active_hand_index + 1} bust efter double."
        else:
            self.hand_done[self.active_hand_index] = True
            self.message = f"Haand {self.active_hand_index + 1} doublet."
        self._advance_after_hand()

    def action_split(self):
        self._require_player_phase()
        hand = self.player_hand
        first, second = hand[0], hand[1]
        self.player_hands[self.active_hand_index] = [first]
        insert_at = self.active_hand_index + 1
        self.player_hands.insert(insert_at, [second])
        self.hand_bets.insert(insert_at, self.hand_bets[self.active_hand_index])
        self.hand_done[self.active_hand_index] = False
        self.hand_done.insert(insert_at, False)
        self.hand_results.insert(insert_at, None)
        self.last_event = "split"
        self.phase = "player"
        self.message = f"Split: spil haand {self.active_hand_index + 1}. Laeg nyt kort i kameraet."

    def has_open_player_hand(self):
        return bool(self.player_hands) and any(not done for done in self.hand_done)

    def restore_player_input(self):
        if self.has_open_player_hand():
            self.phase = "player"

    def _require_player_phase(self):
        if self.phase != "player" or not self.has_open_player_hand():
            raise RuntimeError("Spillet er ikke klar til spiller-input endnu.")

    def _read_player_card(self):
        if isinstance(self.reader, YOLOCardReader):
            visible_count = len(self.player_hand)
            return self.reader.read_next_player_card(visible_count)
        return self.reader.read_one_card()

    def _settle_active_bust(self):
        idx = self.active_hand_index
        self.hand_results[idx] = -self.hand_bets[idx]
        self.hand_done[idx] = True

    def _advance_after_hand(self):
        next_index = self._next_open_hand_index()
        if next_index is not None:
            self.active_hand_index = next_index
            self.phase = "player"
            self.message += f" Nu haand {next_index + 1}."
            return
        self._dealer_phase()

    def _next_open_hand_index(self):
        for idx in range(self.active_hand_index + 1, len(self.player_hands)):
            if not self.hand_done[idx]:
                return idx
        for idx in range(0, self.active_hand_index):
            if not self.hand_done[idx]:
                return idx
        return None

    def _dealer_phase(self):
        self.phase = "dealer"
        if any(result is None for result in self.hand_results):
            while hand_total(self.dealer_hand) < 17:
                self.dealer_hand.append(self.dealer_reader.read_one_card())

        dealer_total = hand_total(self.dealer_hand)
        total_delta = 0
        summaries = []
        for idx, hand in enumerate(self.player_hands):
            if self.hand_results[idx] is None:
                self.hand_results[idx] = self._score_hand(hand, dealer_total, self.hand_bets[idx])
            total_delta += self.hand_results[idx]
            summaries.append(self._result_label(idx, self.hand_results[idx]))

        self.result_delta = total_delta
        self.balance += total_delta
        self.phase = "result"
        self.last_event = "result"
        self.message = " | ".join(summaries)

    def _score_hand(self, hand, dealer_total, bet):
        player_total = hand_total(hand)
        if len(hand) == 2 and player_total == 21 and len(self.player_hands) == 1:
            if len(self.dealer_hand) == 2 and dealer_total == 21:
                return 0
            return int(bet * 1.5)
        if dealer_total > 21:
            return bet
        if player_total > dealer_total:
            return bet
        if player_total == dealer_total:
            return 0
        return -bet

    def _result_label(self, idx, result):
        hand_no = idx + 1
        if result > 0:
            return f"Haand {hand_no}: +{result}"
        if result < 0:
            return f"Haand {hand_no}: {result}"
        return f"Haand {hand_no}: push"

    def get_recommendation(self):
        if not self.dealer_hand:
            return "H", "Hit"
        return BasicStrategy.recommend(self.player_hand, self.dealer_hand[0][0])
