import numpy as np
import pandas as pd


df_F1 = pd.read_csv('Formula1_2026Season_RaceResults.csv')


# Find the largest time gap between 1st and 2nd place finishers

second_place_times = df_F1[df_F1['Position'] == "2"].copy()
second_place_times["Gap_s"] = pd.to_numeric(second_place_times["Time/Retired"].str.replace("+", ""), errors="coerce")
largest_gap_row = second_place_times.loc[second_place_times["Gap_s"].idxmax()]
print("Largest gap between 1st and 2nd place:")
print(largest_gap_row["Track"], largest_gap_row["Gap_s"], largest_gap_row["Driver"])
print("\n")


# Who had the most points after the 5th race, not including sprint races?

df_F1["Race"] = pd.factorize(df_F1["Track"])[0] + 1
championship_after_5th_race = df_F1[df_F1['Race'] <= 5].groupby('Driver')['Points'].sum().sort_values(ascending=False)
print("Championship standings after 5th race:")
print(championship_after_5th_race)
print("\n")


# Who won Monaco?

monaco_winner = df_F1[(df_F1["Track"] == "Monaco") & (df_F1["Position"] == "1")]["Driver"].values[0]
print("Monaco Grand Prix winner:")
print(monaco_winner)
print("\n")


# Who had the most DNFs?

dnfs = df_F1[df_F1["Time/Retired"] == "DNF"]
dnf_counts = dnfs.groupby("Driver").size().sort_values(ascending=False)
print("Drivers with the most DNFs:")
print(dnf_counts.head(5))
print("\n")


# Who has the most number of fastest laps?
fastest_lap = df_F1[df_F1['Set Fastest Lap'] == 'Yes']
fastest_lap_counts = fastest_lap.groupby('Driver')['Set Fastest Lap'].count().sort_values(ascending=False)
print("Drivers with the most fastest laps:")    
print(fastest_lap_counts.head(5))


# Through the season so far how many different drivers have held the second place drivers championship position, and who were they?

df_F1["Race"] = pd.factorize(df_F1["Track"])[0] + 1

secondplace_changes = 0
previous_secondplace = None
secondplace_drivers = set()

for race in range(1, df_F1["Race"].max() + 1):
    results_so_far = df_F1[df_F1["Race"] <= race]
    standings = results_so_far.groupby("Driver")["Points"].sum().sort_values(ascending=False)
    current_secondplace = standings.index[1]

    # Flag ties: if 1st and 2nd have equal points, "the leader" is ambiguous
    if standings.iloc[0] == standings.iloc[1] or standings.iloc[1] == standings.iloc[2]:
        print(f"  Race {race}: TIE for the lead on {standings.iloc[0]} points")

    print(race, current_secondplace, standings.iloc[1])
    secondplace_drivers.add(current_secondplace)

    if previous_secondplace is not None and current_secondplace != previous_secondplace:
        secondplace_changes += 1
    previous_secondplace = current_secondplace

print(f"Second place changes: {secondplace_changes}")
print(f"Different second place drivers: {len(secondplace_drivers)}")



# Which driver outperformed their teammate the most across all races, and by how many points?

team_points = df_F1.groupby(["Team", "Driver"])["Points"].sum().reset_index()
print(team_points.sort_values(["Team", "Points"], ascending=[True, False]))
print(team_points.groupby("Team").size())
team_points["Team_total"] = team_points.groupby("Team")["Points"].transform("sum")
team_points["Teammate_points"] = team_points["Team_total"] - team_points["Points"]
team_points["Gap"] = team_points["Points"] - team_points["Teammate_points"]

best = team_points.loc[team_points["Gap"].idxmax()]
print(best["Driver"], best["Team"], best["Gap"])


# Longest run of consecutive races scoring points, and whose was it?

df_F1["Race"] = pd.factorize(df_F1["Track"])[0] + 1
num_races = df_F1["Race"].max()

best_runs = {}

for driver, rows in df_F1.groupby("Driver"):
    scored_races = set(rows.loc[rows["Points"] > 0, "Race"])

    longest = 0
    current = 0
    for race in range(1, num_races + 1):
        if race in scored_races:
            current += 1
            longest = max(longest, current)
        else:
            current = 0

    best_runs[driver] = longest

runs = pd.Series(best_runs).sort_values(ascending=False)
print(runs.head(5))



# In ferrari how many races did driver A finish ahead of their teammate, name the drivers and the number of races?

ferrari = df_F1[df_F1["Team"] == "Ferrari"].copy()
print(ferrari["Driver"].unique())

ferrari["Pos"] = pd.to_numeric(ferrari["Position"], errors="coerce")
h2h = ferrari.pivot(index="Race", columns="Driver", values="Pos")
print(h2h)
h2h = h2h.fillna(99)
a, b = h2h.columns

a_ahead = (h2h[a] < h2h[b]).sum()
b_ahead = (h2h[b] < h2h[a]).sum()
neither = ((h2h[a] == 99) & (h2h[b] == 99)).sum()

print(f"{a} ahead: {a_ahead}, {b} ahead: {b_ahead}, both not classified: {neither}")