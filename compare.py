import ollama
import os
import time
from datetime import datetime   
import csv
import pynvml

RESULTS_FILE = "results_log.csv"

# Connect to the GPU
pynvml.nvmlInit()
gpu = pynvml.nvmlDeviceGetHandleByIndex(0)

def gpu_energy_joules():
    # Total energy the GPU has used since the driver loaded (reported in millijoules)
    return pynvml.nvmlDeviceGetTotalEnergyConsumption(gpu) / 1000

models = ["qwen3.5:0.8b", "qwen3.5:4b", "qwen3.5:9b", "qwen3.5:27b"]
prompt = "Explain why the sky is blue in two sentences."
run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# Measure idle power for 10 seconds as a baseline
e0 = gpu_energy_joules()
time.sleep(10)
idle_watts = (gpu_energy_joules() - e0) / 10
print(f"Idle GPU power: {idle_watts:.0f} W")

# Only write the header if the file doesn't exist yet
write_header = not os.path.exists(RESULTS_FILE)

with open(RESULTS_FILE, "a", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    if write_header:
        writer.writerow(["model", "total_seconds", "tokens", "tokens_per_second", "energy_wh", "avg_watts", "joules_per_token", "answer"])
    
    for m in models:
        e_start = gpu_energy_joules()
        start = time.time()
        r = ollama.generate(model=m, prompt=prompt)
        total =  time.time() - start
        joules = gpu_energy_joules() - e_start

        
        tokens = r["eval_count"]
        tps = tokens / (r["eval_duration"] / 1e9)
        energy_wh = joules / 3600          # 1 Wh = 3,600 joules
        avg_watts = joules / total
        j_per_token = joules / tokens
        answer = r["response"].strip()  

        writer.writerow([m, round(total, 1), tokens, round(tps, 1),round(energy_wh, 3), round(avg_watts), round(j_per_token, 2), answer])
        print(f"\n=== {m}: {tps:.1f} tok/s, {total:.1f}s, {energy_wh:.3f} Wh, ~{avg_watts:.0f} W avg ===")
        
        print(answer)


pynvml.nvmlShutdown()
print(f"\nResults added to {RESULTS_FILE}")