# B2 Component prices, power draw, Bangladesh context (checked 10 Nov 2026)

## Method limits (read first)
- Amazon.com (search and product pages), PCPartPicker, TechPowerUp, Micro Center and Newegg search pages are blocked to WebFetch (robots_disallowed / client_error). Search snippets in this environment return titles and URLs only, with no prices.
- Therefore almost no Amazon.com retail listings were captured. The only Amazon-sourced prices are two kits from the third-party tracker rampricesusa.com, which reports Amazon prices.
- Most prices come from fetched Best Buy, Newegg and B&H product pages (metadata price). Where the page text was ambiguous this is stated.
- The target of 4-5 listings per item was NOT reached for any item. Averages over 1-3 listings are indicative only.
- Tags: [fetched] = page opened and price read. [tracker] = Amazon price reported by rampricesusa.com (fetched).

## 1. CPUs
| Item | Retailer | Price (USD) | URL | Tag / note |
|---|---|---|---|---|
| Ryzen 5 9600X | Best Buy | 279 (page metadata; page also shows "Save $73.01", implying about 205.99 sale, unconfirmed; "Unavailable from this seller") | https://www.bestbuy.com/product/amd-ryzen-5-9600x-6-core-12-thread-3-9-ghz-5-4-ghz-max-boost-socket-am5-pci-express-5-0-unlocked-desktop-processor-silver/JXKQHH5XVY | [fetched] ambiguous |
| Ryzen 7 9700X | Best Buy | 359 (metadata; no sale shown) | https://www.bestbuy.com/product/amd-ryzen-7-9700x-8-core-16-thread-3-8-ghz-5-5-ghz-max-boost-socket-am5-pci-express-5-0-unlocked-desktop-processor-silver/JXKQHH5XFW | [fetched] |
| Ryzen 9 9950X | Best Buy | 649 (metadata; "Save $90" banner implies about 559 sale, unconfirmed) | https://www.bestbuy.com/product/amd-ryzen-9-9950x-16-core-32-thread-4-3-ghz-5-7-ghz-max-boost-socket-am5-pci-express-5-0-unlocked-desktop-processor-silver/JXKQHH5XP5 | [fetched] ambiguous |
| Threadripper 9960X | Best Buy | 1,601.37 (metadata; "New" range 1,596.67-1,670.72) | https://www.bestbuy.com/product/amd-ryzen-threadripper-9960x-24-core-48-thread-4-2-ghz-5-4-ghz-max-boost-socket-str5-unlocked-desktop-processor-black/JXKQHH5L23 | [fetched] |
| Threadripper 9960X | Newegg (ships from China, third party) | 3,999.99 | https://www.newegg.com/p/14U-008D-000K0 | [fetched] outlier, do not average |
| Ryzen 5 8400F | B&H | 169.00 (was 187.00) | https://www.bhphotovideo.com/c/product/1825663-REG/amd_100_100001591box_amd_ryzen_5_8400f.html | [fetched] |
| Ryzen 5 7600 | - | NOT FOUND | - | - |

Rejected: a Tom's Hardware CPU price article was dated 2 Nov 2024 (stale, not used).

## 2. Motherboards
| Item | Retailer | Price | URL | Tag |
|---|---|---|---|---|
| B650/B850 ATX | NOT FOUND (ASUS TUF B650M-E WIFI page on Newegg showed no price; MSI MAG B650 Tomahawk page failed) | - | - | - |
| X870E (two x16-length slots) | NOT FOUND | - | - | - |
| TRX50 | NOT FOUND | - | - | - |

## 3. Memory (DDR5)
| Item | Retailer | Price (USD) | URL | Tag / note |
|---|---|---|---|---|
| 32GB DDR5 kit | NOT FOUND for a specific 2x16GB 6000 listing. Context: Tom's Hardware (article dated 28 Jul 2026) said you cannot buy 32GB DDR5 for under $379; Crucial Pro 32GB DDR5-6000 was $459 and G.Skill Trident Z5 Neo 32GB 6000 was $599.99 | 379 floor / 459 / 599.99 | https://www.tomshardware.com/pc-components/ram/one-year-into-the-ai-induced-ram-apocalypse-how-much-does-memory-actually-cost-and-is-there-hope-for-a-more-affordable-future | secondary source, July 2026, not a current listing |
| 64GB (2x32GB) | Amazon (G.Skill Ripjaws S5 DDR5-5600 CL28, ASIN B0BHJKP1N9) | 370.31, in stock, 9 Nov 2026 | https://amazon.com/dp/B0BHJKP1N9 (via https://rampricesusa.com/desktop-ram-prices) | [tracker] Amazon |
| 64GB (2x32GB) | Best Buy (Corsair Vengeance RGB DDR5-6000 CMH64GX5M2N6000Z40, gray) | 1,112.99 (metadata) | https://www.bestbuy.com/product/corsair-vengeance-rgb-64gb-2-x-32gb-288-pin-pc-ram-ddr5-6000-pc5-48000-desktop-memory-model-cmh64gx5m2n6000z40-gray/J39TSC9FFW | [fetched] |
| 64GB (2x32GB) | Newegg (Corsair Vengeance CMK64GX5M2B6000Z30W DDR5-6000) | 1,159.99 | https://www.newegg.com/p/20-982-241 | [fetched] |
| 128GB (2x64GB) | Amazon (G.Skill Trident Z5 Neo RGB F5-6000J3444F64GX2-TZ5NR, ASIN B0FFK132L2) | 3,899.99 on 9 Nov 2026 (tracker's 21-day low 395.00, average 561.90; tracker itself flags this as suspicious, likely a marketplace-seller spike) | https://rampricesusa.com/products/B0FFK132L2 | [tracker] Amazon, treat as outlier |
| 128GB (2x64GB) | Newegg (Crucial Pro 128GB DDR5-5600 CP2K64G56C46U5) | 1,451.45 | https://www.newegg.com/crucial-128gb-ddr5-5600/p/N82E16820156418 | [fetched] |
| 128GB (2x64GB) | Best Buy (G.Skill Ripjaws S5 6000) | metadata 4,127.99 but "no longer available new" | https://www.bestbuy.com/product/g-skill-ripjaws-s5-128gb-2x64gb-ddr5-6000mhz-pc5-48000-desktop-ram-black/J36V4SY3KL | [fetched] exclude |

DDR5 trend:
- rampricesusa.com (tracks Amazon prices, updated 9 Nov 2026): median DDR5 price per GB = $19.37/GB, 99th percentile of its range. Changes: +2.0% over 7 days, +5.4% over 30 days, +21.6% over 90 days. No 12-month series was available on the page. https://rampricesusa.com/ram-price-trends
- Tom's Hardware, 28 Jul 2026: "one year into the AI-induced RAM apocalypse". A year earlier (Prime Day, Jul 2025) a Crucial Pro 32GB DDR5-6000 was $90 (from $119) vs $459 in Jul 2026, about 5x.
- hwbusters.com headline (search result title only, page not opened): DDR5 up about 500% in twelve months; a 128GB kit went from $329 to $3,399. https://hwbusters.com/news/ddr5-memory-prices-are-up-500-in-a-year-and-a-128gb-kit-now-lists-at-3399/
- PCPartPicker price-trend page: blocked, NOT FOUND.

## 4. Storage (1TB / 2TB NVMe)
NOT FOUND. Search returned only listing pages without prices; rampricehistory.com SSD pages are blocked.

## 5. Power supplies
| Item | Retailer | Price | URL | Tag / note |
|---|---|---|---|---|
| 750W Gold ATX 3.1 | NOT FOUND | - | - | - |
| 1000W Gold ATX 3.1 | Best Buy, Seasonic Core GX-1000 | 172.99 (range 172.99-214.68) | https://www.bestbuy.com/product/seasonic-core-gx-1000-atx3-1000-w-atx-3-1-80-plus-gold-certified-full-modular-power-supply/J3K9WPVX9Y | [fetched] |
| 1000W Gold ATX 3.1 | Newegg, unbranded-title 1000W fully modular, ATX 3.1/PCIe 5.1 | 143.99 | https://www.newegg.com/p/3C6-0688-02NW7 | [fetched] |
| 1000W Gold (not shown as ATX 3.1) | Newegg, be quiet Pure Power 12 1000W (ATX 12V, non-modular) | 89.90 (was 99.99) | https://www.newegg.com/p/N82E16817371152 | [fetched] spec mismatch, excluded from average |
| 1600W Platinum/Titanium | NOT FOUND | - | - | - |

## 6. Case, air cooler, 360mm AIO
NOT FOUND. (A Newegg case page fetched was a micro-ATX JONSPLUS Z20 at $99.00, not a mid-tower ATX airflow case; not used.)

## 7. UPS 1500VA
| Item | Retailer | Price | URL | Tag |
|---|---|---|---|---|
| CyberPower CP1500AVRLCD3 (1500VA/900W, LCD, line-interactive AVR) | Newegg | 199.95 | https://www.newegg.com/p/N82E16842102441 | [fetched] |
| CyberPower CP1500AVRLCDTAA (1500VA/900W, TAA version) | Newegg | 269.95 | https://www.newegg.com/p/N82E16842102413 | [fetched] |
| CyberPower PR1500RTXL2UTAA (sine wave, 1500VA/1500W) | Newegg | no price, out of stock | https://www.newegg.com/p/N82E16842102442 | [fetched] |

## Summary table
| Item | Average current price (USD) | Listings | From Amazon | Date checked |
|---|---|---|---|---|
| Ryzen 5 9600X | 279 (possible sale about 206) | 1 | 0 | 2026-11-10 |
| Ryzen 7 9700X | 359 | 1 | 0 | 2026-11-10 |
| Ryzen 9 9950X | 649 (possible sale about 559) | 1 | 0 | 2026-11-10 |
| Threadripper 9960X | 1,601.37 (Best Buy; Newegg 3,999.99 is an outlier) | 2 | 0 | 2026-11-10 |
| Ryzen 5 8400F | 169 | 1 | 0 | 2026-11-10 |
| Ryzen 5 7600 | NOT FOUND | 0 | 0 | - |
| B650/B850, X870E, TRX50 boards | NOT FOUND | 0 | 0 | - |
| DDR5 32GB | NOT FOUND (secondary: 379 floor, 459 Crucial Pro, Jul 2026) | 0 | 0 | - |
| DDR5 64GB | 881.10 (370.31, 1,112.99, 1,159.99; very wide spread) | 3 | 1 (tracker) | 2026-11-10 |
| DDR5 128GB | 2,675.72 (3,899.99 and 1,451.45; unreliable) | 2 | 1 (tracker) | 2026-11-10 |
| 1TB / 2TB NVMe | NOT FOUND | 0 | 0 | - |
| 750W PSU | NOT FOUND | 0 | 0 | - |
| 1000W Gold ATX 3.1 PSU | 158.49 (172.99, 143.99) | 2 | 0 | 2026-11-10 |
| 1600W PSU | NOT FOUND | 0 | 0 | - |
| Case, air cooler, 360mm AIO | NOT FOUND | 0 | 0 | - |
| 1500VA UPS | 234.95 (199.95, 269.95) | 2 | 0 | 2026-11-10 |

## Power draw
| Config | Measure | Value | Source | Scope / note |
|---|---|---|---|---|
| RTX 5060 Ti 16GB | System idle / load | 105 W idle, 291 W load | https://www.club386.com/nvidia-geforce-rtx-5060-ti-16gb-review-course-correction/ | Whole system, Ryzen 9 7950X3D test rig. Extraction said "the review's chart reports"; confirm the load number is the 5060 Ti and not a comparison card before citing |
| RTX 5060 Ti 16GB | GPU only | No absolute idle or load watts in text; PNY card within about 10 W of RTX 4060 Ti 16GB | https://www.tomshardware.com/pc-components/gpus/nvidia-geforce-rtx-5060-ti-16gb-review/9 | Card-only (PCAT) |
| RTX 5080 | Rated TBP | 360 W (spec, not measured) | https://www.techspot.com/review/2944-nvidia-geforce-rtx-5090/ | No measured idle/load found |
| RTX 5090 | GPU only, gaming | 572 W avg (Cyberpunk 2077 4K RT Ultra), 560 W (A Quiet Place); rated 575 W; idle not reported | https://www.tomshardware.com/pc-components/gpus/nvidia-geforce-rtx-5090-review/8 | Card-only (PCAT v2) |
| RTX 5090 | GPU only | 492 W avg (Last of Us Part I, 4K) | https://www.techspot.com/review/2944-nvidia-geforce-rtx-5090/ | Test rig Ryzen 7 9800X3D, 1000 W PSU |
| RTX PRO 6000 Blackwell Workstation (single) | Rated | 600 W configured max | https://www.pugetsystems.com/labs/articles/nvidia-rtx-pro-6000-blackwell-workstation-content-creation-review/ | Spec only; Puget test rig Ryzen 9 9950X, 1600 W PSU; no measured watts |
| RTX PRO 6000 (single / dual) | Estimate | 450-600 W single; about 1,200 W dual (derived by doubling) | https://365retail.co.uk/which-psu-is-needed-for-an-rtx-pro-6000-blackwell-gpu-and-a-multi-gpu-ai-workstation/ | Estimate by a retailer, 18 May 2026, not a measurement |
| Ryzen 9000 desktop idle | - | NOT FOUND | - | - |
| RTX 5090 / 5080 / PRO 6000 whole-system idle and load | - | NOT FOUND | - | TechPowerUp blocked |

## Bangladesh
| Item | Value | Source | Tag |
|---|---|---|---|
| Residential top slab (over 600 units/month) | Tk 17.35/kWh (was 15.40), about $0.139 | https://www.tbsnews.net/bangladesh/energy/retail-power-tariff-hiked-tk152-amid-subsidy-cuts-1453181 (BERC decision 3 Jun 2026, effective June billing) | [fetched] |
| Commercial | Tk 15.36-18.40/kWh (was 13.46-16.00), about $0.123-0.148. The article did not name the LT-E sub-category or time-of-day split | same | [fetched] |
| Small industry | Tk 12.73/kWh (was 11.05), about $0.102 | same | [fetched] |
| Exchange rate | 124.42 BDT/USD weighted average (bid 124.40, ask 124.45), Bangladesh Bank, 10 Nov 2026 | https://www.bb.org.bd/en/index.php/econdata/exchangerate | [fetched] |
| RTX 5060 Ti 16GB (MSI Ventus 3X OC) | Tk 122,000 (about $981 at 124.42), in stock | https://www.startech.com.bd/msi-geforce-rtx-5060-ti-16g-ventus-3x-oc-graphics-card | [fetched] metadata price |
| RTX 5080 (MSI Ventus 3X OC) | Tk 265,900 (about $2,137), in stock | https://www.startech.com.bd/msi-geforce-rtx-5080-16g-ventus-3x-oc-graphics-card | [fetched] |
| RTX 5090 (MSI Ventus 3X OC) | Tk 699,900 (about $5,625), out of stock | https://www.startech.com.bd/msi-geforce-rtx-5090-32g-ventus-3x-oc-graphics-card | [fetched] |
| Premium over US price | NOT COMPUTED: US prices for the same cards were not retrieved | - | - |
| Import duty / VAT / AIT | FY2026-27 budget (reported 11 Jun 2026) proposes complete withdrawal of customs duty and VAT on laptops, desktop computers, servers, printers and monitors, and cutting advance tax on printers and portable data-processing machines from 5% to 2%. Graphics cards and components are not mentioned in the article; these were proposals with no effective date given, enactment not confirmed. Existing GPU duty rate: NOT FOUND | https://thefinancialexpress.com.bd/budget-2026-27/budget-for-fy27-offers-relief-to-consumers-through-tax-cuts-on-essentials | [fetched] |
| Ryans / Techland prices | NOT FOUND (only Star Tech checked) | - | - |
