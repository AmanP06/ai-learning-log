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

