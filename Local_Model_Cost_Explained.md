# What It Costs to Run an AI Model on Your Own PC

Bangladesh prices, in taka (Tk). November 2026.

## 1. The short answer

One local AI box costs about **Tk 21,000–25,000 a month**:

| Part | Tk per month |
|---|---|
| Hardware, maintenance and staff (fixed) | about 20,075 |
| Electricity | about 1,100–4,700, depending on how busy the box is |

The fixed part is about 85–95% of the bill. So **the more tasks you run, the cheaper each task gets.**

---

## 2. Where the numbers come from

| What | How we got it |
|---|---|
| Energy per task | **Measured** on a real PC: RTX 3080 Ti GPU, Ryzen 9 5950X CPU, 64 GB RAM, 6 Nov 2026. GPU read from the NVIDIA power counter, CPU from Windows' energy meter. |
| Seconds and tokens per task | **Measured** on the same PC, 7 small open models (1.7B–12B), 13 task types |
| Hardware prices | **Bangladesh shop prices** (Star Tech, PQS), 2 Nov 2026 |
| Electricity price | **Tk 15.36 per kWh**, the commercial tariff, before VAT |
| Rest of the PC (RAM, fans, disk) | **Assumed** 20–60 W. No wall meter was used. |
| Power-supply efficiency | **Assumed** 85–90% |
| Life, maintenance, staff | **Assumed**, see Section 3 |

Where something is assumed, the range is shown. A wall power meter would replace the two assumed power values.

---

## 3. Hardware cost

### What the box contains (RTX 5080 build)

| Part | Price (Tk) |
|---|---|
| GPU: RTX 5080 16 GB | 238,000 |
| CPU: Ryzen 7 9700X | 25,500 |
| Motherboard: AM5 B850 | 19,100 |
| RAM: 32 GB DDR5 | 40,000 |
| SSD: 1 TB NVMe | 26,500 |
| Power supply: 850 W Gold | 12,650 |
| Case | 7,799 |
| UPS: 1 kVA online | 24,000 |
| **Total** | **393,549** |

> Note: the power measurements were taken on an **RTX 3080 Ti**. The RTX 5080 box is the one you would buy today. We assume it is at least as fast and uses about the same energy per task. That has not been measured yet.

### Turning the price into a monthly cost

You pay for the box once, but it is used for 3 years. So we spread the price over 36 months, including the interest you lose or pay on the money (bank lending rate 11.83% a year).

**Formula (loan repayment):**

```
Monthly hardware cost = Price × r ÷ (1 − (1 + r)^−n)

r = yearly interest ÷ 12 = 0.1183 ÷ 12 = 0.00986
n = number of months = 3 years × 12 = 36
```

**Example:**

```
393,549 × 0.00986 ÷ (1 − 1.00986^−36) = 393,549 × 0.0331 ≈ Tk 13,040 a month
```

(Without interest it would be 393,549 ÷ 36 = Tk 10,930 a month.)

### Fixed monthly cost

| Item | Formula | Tk per month |
|---|---|---|
| Hardware | from above | 13,040 |
| Maintenance (repairs, parts) | 12% of price per year ÷ 12 = 393,549 × 0.12 ÷ 12 | 3,935 |
| Staff (10% of a sysadmin's time, salary about Tk 31,000) | 31,000 × 0.10 | 3,100 |
| **Fixed total** | | **≈ 20,075** |

---

## 4. Electricity and energy

### Basic units

```
Energy (joules, J)   = Power (watts, W) × Time (seconds)
Energy (kWh)         = Watts × Hours ÷ 1,000
1 kWh                = 3,600,000 J
Electricity bill (Tk) = kWh × 15.36
```

### How much power the PC draws (measured)

| PC state | GPU (W) | CPU (W) | Whole PC at the wall (W) | kWh in a month (730 h) | Bill per month (Tk) |
|---|---|---|---|---|---|
| On, model loaded, doing nothing | 28 | 41 | 99–152 | 73–111 | 1,100–1,700 |
| Working non-stop | 304 | 67 | 434–506 | 317–370 | 4,900–5,700 |

**Whole PC formula:**

```
Whole PC watts = (GPU watts + CPU watts + rest of PC 20–60 W) ÷ power-supply efficiency 0.85–0.90
```

**Example (working non-stop):**

```
(304 + 67 + 20) ÷ 0.90 = 434 W
(304 + 67 + 60) ÷ 0.85 = 506 W
```

**Key point:** just leaving the PC on costs about **Tk 1,100–1,700 a month** even if it answers nothing.

### Energy per task (measured, tasks run back to back)

| Task | Model | Seconds per task | Whole PC energy (J) | Tk per task |
|---|---|---|---|---|
| Bank chat intent (English) | Gemma 4 E4B | 0.10 | 44–51 | 0.00019–0.00022 |
| Sentiment (Bangla) | Gemma 4 E4B | 0.09 | 39–46 | 0.00017–0.00020 |
| Reading questions (English) | Gemma 4 E4B | 0.29 | 123–144 | 0.00053–0.00061 |
| Reading questions (English) | Qwen3.5 9B | 0.49 | 223–259 | 0.00095–0.00110 |
| Translation, English to Bangla | Gemma 4 E4B | 0.31 | 142–165 | 0.00061–0.00070 |
| Receipt reading (image) | Gemma 4 12B | 1.86 | 817–952 | 0.0035–0.0041 |

**Formula and example (bank intent, 51 J):**

```
Tk per task = Joules ÷ 3,600,000 × 15.36
            = 51 ÷ 3,600,000 × 15.36 = Tk 0.00022
```

Running a task costs a tiny fraction of a paisa. Bigger models and longer answers take more seconds, so they use more energy.

---

## 5. Putting it together: monthly bill

**Formula:**

```
Monthly cost   = Fixed cost + Electricity
Cost per task  = Monthly cost ÷ Tasks per month
```

**Example: Gemma 4 E4B answering English reading questions (measured row)**

| Tasks per month | Electricity (Tk) | Fixed (Tk) | Total (Tk) | Tk per task |
|---|---|---|---|---|
| 10,000 | 1,120–1,720 | 20,075 | 21,200–21,790 | 2.1–2.2 |
| 100,000 | 1,290–1,890 | 20,075 | 21,360–21,970 | 0.21–0.22 |
| 1,000,000 | 2,200–2,860 | 20,075 | 22,280–22,930 | 0.022–0.023 |
| 6,400,000 (box 70% busy, its practical maximum) | 3,930–4,690 | 20,075 | 24,000–24,760 | 0.0038–0.0039 |

Electricity rises less than you'd expect with volume because most of it is the idle draw. Beyond 70% busy you need a **second box**, which adds another Tk ~20,000 a month.

### How many tasks one box can handle

```
Tasks per month = 730 hours × 3,600 seconds × 0.70 busy ÷ seconds per task
```

**Example (bank intent, 0.10 s):**

```
730 × 3,600 × 0.70 ÷ 0.10 ≈ 18.4 million tasks a month
```

A slower task, such as reading at 0.29 s, fits about 6.4 million.

---

## 6. Cost per correct answer

Wrong answers still cost money. If the model is right 97% of the time:

```
Cost per correct answer = Cost per task ÷ Accuracy
Example at 100,000 tasks: 0.22 ÷ 0.97 = Tk 0.23
```

Measured accuracy is high only on simple tasks (reading questions in English, bank chat intents: 92–100%). Handwriting, forms and receipts score low (0–60%), so their cost per correct answer is much higher. The samples are small (16–30 questions each), so retest before relying on them.

---

## 7. What is NOT included

- Air conditioning for the room. Adds roughly 25% to electricity.
- Diesel backup during power cuts.
- 5% VAT on electricity.
- Bigger GPUs (RTX PRO 6000, L40S, H100). Their prices are known, but their speed has not been measured, so their cost per task is unknown.
- Agent workflows (an AI calling itself many times). Not measured.

---

## 8. Source files (for checking)

| What | File |
|---|---|
| Energy measurements | `model_c_rtx3080ti_benchmark/results/energy_batch/energy_token_cost_by_task.md` |
| Cost per correct answer and accuracy | `model_c_rtx3080ti_benchmark/results/energy_batch/taka_per_success_by_task.md` |
| Hardware prices, life, maintenance, staff | `model_c_rtx3080ti_benchmark/inputs/hardware_profiles.yaml` |
| Interest rate, tariffs | `model_c_rtx3080ti_benchmark/inputs/cost_inputs_4opt.yaml`, `model_c_rtx3080ti_benchmark/economics_scenarios.yaml` |
| Cost model code | `model_c_rtx3080ti_benchmark/cost_model_4opt.py` |
