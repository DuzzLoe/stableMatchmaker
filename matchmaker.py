import json
import os
import customtkinter as ctk
from tkinter import messagebox

# --- UI Component ---
class MatchmakerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self._init_players()
        self.max_match_history = 10

        self.title("Stable Matchmaker")
        self.geometry("900x600")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar (Player Management) ---
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        self.logo_label = ctk.CTkLabel(self.sidebar, text="Players", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.pack(pady=20)

        self.player_scroll = ctk.CTkScrollableFrame(self.sidebar, label_text="Select Players")
        self.player_scroll.pack(fill="both", expand=True, padx=10, pady=10)

        self.player_checkboxes = {}

        self.add_entry = ctk.CTkEntry(self.sidebar, placeholder_text="New Player Name")
        self.add_entry.pack(pady=(10, 0), padx=10)
        self.add_btn = ctk.CTkButton(self.sidebar, text="Add Player", command=self.add_player)
        self.add_btn.pack(pady=10, padx=10)

        # --- Main View ---
        self.main_view = ctk.CTkFrame(self, corner_radius=15)
        self.main_view.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        self.match_btn = ctk.CTkButton(self.main_view, text="Create Teams", height=50,
                                       font=ctk.CTkFont(size=16, weight="bold"), command=self.generate_teams)
        self.match_btn.pack(pady=20)

        self.team_frame = ctk.CTkFrame(self.main_view, fg_color="transparent")
        self.team_frame.pack(fill="both", expand=True, padx=20)

        self.team_a_frame = ctk.CTkTextbox(self.team_frame, width=300, font=("Consolas", 14))
        self.team_a_frame.grid(row=0, column=0, padx=10, pady=10)

        self.team_b_frame = ctk.CTkTextbox(self.team_frame, width=300, font=("Consolas", 14))
        self.team_b_frame.grid(row=0, column=1, padx=10, pady=10)

        self.win_a_btn = ctk.CTkButton(self.team_frame, text="Team A Win", fg_color="green", state="disabled", command=lambda: self.record_match(self.current_match["A"], self.current_match["B"]))
        self.win_a_btn.grid(row=1, column=0, pady=10)

        self.win_b_btn = ctk.CTkButton(self.team_frame, text="Team B Win", fg_color="green", state="disabled", command=lambda: self.record_match(self.current_match["B"], self.current_match["A"]))
        self.win_b_btn.grid(row=1, column=1, pady=10)

        self.current_match = None
        self.refresh_player_list()

    def _init_players(self, db_path="players.json"):
        self.db_path = db_path
        self.default_rating = 1500
        self.uncertainty_limit = 10
        self.players = self._load_db()

    def _load_db(self):
        if not os.path.exists(self.db_path):
            return {}
        with open(self.db_path, "r") as f:
                return json.load(f)

    def save_db(self):
        with open(self.db_path, "w") as f:
            json.dump(self.players, f, indent=4)

    def balance_teams(self, selected_names):
        pool = []
        for name in selected_names:
            pool.append(self.players[name])

        pool.sort(key=lambda x: x["rating"], reverse=True)

        team_a, team_b = [], []
        for i, player in enumerate(pool):
            if i % 2 == 0:
                team_a.append(player)
            else:
                team_b.append(player)
        return team_a, team_b

    def calculate_rating(self, player, result_probability, won: bool):
        name = player["name"]
        player["match_history"].insert(0, won)

        while len(player["match_history"]) > self.max_match_history:
            player["match_history"].pop(1)

        if len(player["match_history"]) >= self.max_match_history:
            uncertainty_scaler = 1
        else:
            uncertainty_scaler = self.max_match_history - len(player["match_history"])
            uncertainty_scaler *= 2 / self.max_match_history

        # I don't think I like what this does
        # streak = 0
        # for result in player["match_history"]:
        #     if result is True:
        #         streak += 1
        #     if result is False:
        #         streak -= 1
        # if won:
        #     streak_adjustment = 1 + (streak / self.max_match_history)
        # else:
        #     streak_adjustment = 1 - (streak / self.max_match_history)

        # Max increase
        upset_scaler = ((1 - result_probability) * 2) ** 2

        # Perfectly balanced matches change MMR by 15
        # mmr_change = 15 * uncertainty_scaler * streak_adjustment * upset_scaler
        mmr_change = 15 * uncertainty_scaler * upset_scaler

        if won:
            self.players[name]["rating"] += round(mmr_change)
        else:
            self.players[name]["rating"] -= round(mmr_change)

    def refresh_player_list(self):
        for widget in self.player_scroll.winfo_children():
            widget.destroy()

        self.player_checkboxes = {}
        sorted_players = sorted(self.players.items(), key=lambda x: x[1]["name"], reverse=False)

        for name, data in sorted_players:
            var = ctk.BooleanVar()
            cb = ctk.CTkCheckBox(self.player_scroll, text=f"{name} ({data["rating"]})", variable=var)
            cb.pack(anchor="w", pady=5)
            self.player_checkboxes[name] = var

    def add_player(self):
        name = self.add_entry.get().strip()

        if name and name not in self.players:
            self.players[name] = {"name": name, "rating": self.default_rating, "match_history": []}
            self.save_db()
            self.add_entry.delete(0, "end")
            self.refresh_player_list()
        else:
            messagebox.showwarning("Error", "Player already exists or name is empty.")

    def generate_teams(self):
        selected = [name for name, var in self.player_checkboxes.items() if var.get()]
        if len(selected) < 2:
            messagebox.showwarning("Error", "Select at least 2 players.")
            return

        t1, t2 = self.balance_teams(selected)
        self.current_match = {"A": t1, "B": t2}

        # Display Teams
        self.team_a_frame.delete("1.0", "end")
        self.team_a_frame.insert("end", "TEAM A\n" + "-"*20 + "\n")
        for p in t1: self.team_a_frame.insert("end", f"{p["name"]}: {p["rating"]}\n")

        self.team_b_frame.delete("1.0", "end")
        self.team_b_frame.insert("end", "TEAM B\n" + "-"*20 + "\n")
        for p in t2: self.team_b_frame.insert("end", f"{p["name"]}: {p["rating"]}\n")

        self.win_a_btn.configure(state="normal")
        self.win_b_btn.configure(state="normal")

    def record_match(self, winner, loser):
        if not self.current_match: return

        avg_winner = sum(p["rating"] for p in winner) / len(winner)
        avg_loser = sum(p["rating"] for p in loser) / len(loser)

        result_probability = 1 / (1 + 10 ** ((avg_loser - avg_winner) / 400))

        for player in winner:
            self.calculate_rating(player, result_probability, True)
        for player in loser:
            self.calculate_rating(player, result_probability, False)

        self.save_db()
        self.win_a_btn.configure(state="disabled")
        self.win_b_btn.configure(state="disabled")
        self.current_match = None
        self.team_a_frame.delete("1.0", "end")
        self.team_b_frame.delete("1.0", "end")

        self.refresh_player_list()

if __name__ == "__main__":
    app = MatchmakerApp()
    app.mainloop()