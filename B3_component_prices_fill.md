# B3 Component price fill (checked 10 Nov 2026)

## Method and caveats (read first)
- Tools: WebSearch and WebFetch only. Amazon, PCPartPicker, TechPowerUp, B&H search, Newegg search pages blocked or returned no data. diskprices.com and rampricesusa.com open but exposed no NVMe rows and only one DDR5 2x32 kit. pangoly.com blocked. Search snippets carry no prices.
- Almost everything below is from Best Buy product pages (fetched). Best Buy pages are cached snapshots with "Holiday Deal" banners. The page metadata price is often the "comparable value" (pre-discount) rather than the sale price. Where a sale price was shown or derivable (comparable minus "Save $"), the sale price is used and the derivation is noted. "derived" = comparable minus Save amount, not printed on the page. Treat these as indicative.
- Amazon-derived listings: only the two from the first pass (rampricesusa.com). No new Amazon listings were obtained.
- Tag [fetched] = product page opened. [listing] = category page row opened. No [snippet] prices were obtained.
- No 4-5 listing target was met for CPUs, SSD, 128GB RAM, 1600W PSU or air cooler.

## 1. DDR5 32GB (2x16GB, 6000)
| Brand/model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| Corsair Vengeance 32GB 6000 CL30 (Z30) | Best Buy | 569.99 holiday deal (list 643.99) | https://www.bestbuy.com/product/corsair-vengeance-32gb-2x16gb-ddr5-6000mhz-z30-amd-expo-intel-xmp-udimm-desktop-memory-black/J39TSCPW2G | [fetched] |
| Corsair Vengeance 32GB 6000 C36 | Best Buy | 499.99 holiday deal (list 586.99) | https://www.bestbuy.com/product/corsair-vengeance-32gb-2x16gb-ddr5-6000mhz-c36-udimm-desktop-memory-black/J39QHTJQZH | [fetched] |
| V-color Manta XSky 32GB 6000 CL30 | Best Buy | 527.99 (metadata; "Save $19" would imply about 509, unconfirmed) | https://www.bestbuy.com/product/v-color-manta-xsky-ddr5-32gb-6000mhz-cl30-rgb-gaming-ram-2x16gb-for-amd-expo-black/J3ZK8ZSPFH | [fetched] |
| Patriot Viper Elite 5 32GB 6000 (VEB532G6030KW) | Newegg | 379.99 | https://www.newegg.com/Desktop-Memory/SubCategory/ID-147 (category page, no product URL) | [listing] |
| Corsair Vengeance RGB 32GB 6000 CL30 (CMH32GX5M2B6000Z30K) | Micro Center | 126.99 (was 149.99, "ships in 5-7 days") | https://microcenter.com/quickView/689370/ | [fetched] OUTLIER: about 4x below every other listing; likely stale cache. Excluded |
Context (first pass): Tom's Hardware 28 Jul 2026 said no 32GB DDR5 under $379.

## 1b. DDR5 64GB (2x32GB)
| Brand/model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| Corsair Vengeance RGB 64GB 6000 CL40 | Best Buy | 1,085.99 metadata ("Save $26" implies about 1,059.99) | https://www.bestbuy.com/product/corsair-vengeance-rgb-ddr5-64gb-2-x-32gb-ddr5-6000-cl40-50-50-96-1-35v-intel-xmp-amd-expo-gray/J39TSCST8J | [fetched] |
| Corsair Vengeance RGB 64GB 6000 CL40 (CMH64GX5M2N6000Z40) | Best Buy | 1,112.99 | https://www.bestbuy.com/product/corsair-vengeance-rgb-64gb-2-x-32gb-288-pin-pc-ram-ddr5-6000-pc5-48000-desktop-memory-model-cmh64gx5m2n6000z40-gray/J39TSC9FFW | [fetched, first pass] |
| Corsair Vengeance CMK64GX5M2B6000Z30W 6000 | Newegg | 1,159.99 | https://www.newegg.com/p/20-982-241 | [fetched, first pass] |
| G.Skill Ripjaws S5 64GB DDR5-5600 CL28 | Amazon via rampricesusa.com | 370.31 | https://rampricesusa.com/products/B0BHJKP1N9 | [tracker] Amazon; 5600 not 6000; low outlier, excluded from the 6000 average |
Typical 6000 MHz 2x32GB price: about 1,060-1,160. No more 6000 kits found.

## 1c. DDR5 128GB (2x64GB)
| Brand/model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| Crucial Pro 128GB DDR5-5600 | Newegg | 1,451.45 | https://www.newegg.com/crucial-128gb-ddr5-5600/p/N82E16820156418 | [fetched, first pass] |
| G.Skill Trident Z5 Neo 128GB 6000 | Amazon via rampricesusa.com | 3,899.99 | https://rampricesusa.com/products/B0FFK132L2 | [tracker] OUTLIER (tracker 21-day low 395, avg 561.90 - likely seller spike). Excluded |
| G.Skill Ripjaws S5 128GB 6000 | Best Buy | 4,127.99, no longer available new | https://www.bestbuy.com/product/g-skill-ripjaws-s5-128gb-2x64gb-ddr5-6000mhz-pc5-48000-desktop-ram-black/J36V4SY3KL | [fetched] excluded |
Only 1 valid listing. Headline-only (page not opened): hwbusters says a 128GB kit now lists at $3,399.

## 2. NVMe SSD
| Capacity | Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|---|
| 1TB | Samsung 990 1TB (MZ-V9V1T0B) | Best Buy | 189.99 holiday deal (list 229.99) | https://www.bestbuy.com/product/samsung-internal-ssd-990-1tb-read-write-speeds-up-to-7250-6450-mb-s-mz-v9v1t0b-am/JJGRF3QVGW/sku/6680742 | [fetched] |
| 1TB | Samsung 9100 Pro 1TB (Gen5) | Best Buy | 249.99 (list 339.99) | https://www.bestbuy.com/product/samsung-9100-pro-1tb-internal-ssd-pcie-gen-5x4-nvme-speeds-up-to-14700-mb-s/J3ZYG2454T/sku/6618929 | [fetched] |
| 2TB | Samsung 990 EVO Plus 2TB | Best Buy | 579.99 (metadata; page text inconsistent) | https://www.bestbuy.com/site/6601257.p?skuId=6601257 | [fetched] |
| 2TB | SanDisk Optimus GX 7100 2TB (Gen4) | Best Buy | 369.99 (list 493.99) | https://www.bestbuy.com/product/sandisk-2tb-optimus-gx-7100-pcie-4-0-x4-m-2-2280-nvme-ssd/JXJ62CQ4YQ/sku/6669298 | [fetched] |
| 2TB | Samsung 9100 Pro 2TB (Gen5) | Best Buy | 399.99 (list 679.99) | https://www.bestbuy.com/product/samsung-9100-pro-2tb-internal-ssd-pcie-gen-5x4-nvme-speeds-up-to-14700-mb-s/J3ZYG24547/sku/6618928 | [fetched] |
NOT FOUND: WD SN850X/SN7100, Crucial P310/T500, Kingston KC3000 prices. Newegg SSD category page shows no prices. Prices are inconsistent between the sale price and "comparable" figures, so the 2TB spread (370-580) is wide.

## 3a. B650 AM5 ATX motherboards
| Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| MSI B650 Gaming Plus WiFi | Best Buy | 127.49 (list 158.96) | https://www.bestbuy.com/product/msi-b650-gaming-plus-wifi-socket-am5-amd-b650-atx-ddr5-wi-fi-7-motherboard-black/J3P7TXLW63/sku/11013255 | [fetched] |
| Gigabyte B650 Eagle AX | Best Buy | 139.99 derived (list 179.99, Save $40) | https://www.bestbuy.com/product/gigabyte-b650-eagle-ax-socket-am5-amd-b650-atx-ddr5-wi-fi-6e-motherboard-black/J3ZW92VHW2 | [fetched] |
| Gigabyte B650 Aorus Elite AX | Best Buy | 149.99 holiday deal (list 229.99) | https://www.bestbuy.com/product/gigabyte-b650-aorus-elite-ax-socket-am5-amd-b650-atx-ddr5-wi-fi-6e-motherboard-black/J3ZW92V2KF | [fetched] |
| ASUS ROG Strix B650-A Gaming WiFi | Best Buy | 189.99 | https://www.bestbuy.com/product/asus-rog-strix-b650-a-gaming-wifi-socket-am5-amd-b650-atx-ddr5-wi-fi-6e-motherboard-white/JJG7VW7WPH/sku/11013216 | [fetched] |
| ASUS TUF Gaming B650E-Plus WiFi | Best Buy | 194.49 (range 194.49-225.90) | https://www.bestbuy.com/product/asus-tuf-gaming-b650e-plus-wifi-socket-am5-amd-b650-atx-ddr5-wi-fi-7-motherboard-black/JJGGLHLTKG/sku/11022357 | [fetched] |

## 3b. X870E AM5 ATX
| Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| MSI MAG X870E Tomahawk WiFi | Best Buy | 189.99 sale (comparable 329.99; figures conflict, treat as doubtful) | https://www.bestbuy.com/product/msi-mag-x870e-tomahawk-wifi-socket-am5-amd-x870-atx-ddr5-wi-fi-7-motherboard-black/J3P7TX6LJP | [fetched] |
| Gigabyte X870E Aorus Elite WiFi7 | Best Buy | 289.99 derived (metadata 354.99, Save $65) | https://www.bestbuy.com/product/gigabyte-x870e-aorus-elite-wifi7-socket-am5amd-x870e-atx-ddr5-wi-fi-7-motherboard-black/J3ZW92V5Y9 | [fetched] |
| ASUS ROG Strix X870E-E Gaming WiFi7 NEO | Best Buy | 599.99 | https://www.bestbuy.com/product/asus-rog-strix-x870e-e-gaming-wi-fi-7-neo-socket-am5-amd-x870e-atx-ddr5-wi-fi-7-motherboard-black/JJGHGS7CT5 | [fetched] |
| ASUS ROG Crosshair X870E Dark Hero | Best Buy | 719.99 (range 683.99-820.36) | https://www.bestbuy.com/product/asus-rog-crosshair-x870e-dark-hero-socket-am5-amd-x870e-atx-ddr5-wi-fi-7-motherboard-black/JJGHGPV945 | [fetched] |
Best Buy pages did not state the number of x16-length slots; the "two x16-length slots" spec is NOT verified for any of these.

## 3c. TRX50
| Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| ASRock TRX50 WS (E-ATX) | Best Buy | 822.54 (range 822.45-836.73) | https://www.bestbuy.com/product/asrock-trx50-ws-extended-atx-motherboard-for-amd-ryzen-threadripper-pro-9000-7000-wx-9000-7000-series/C34K265S8X | [fetched] |
Only 1 TRX50 board found.

## 4. CPUs (no new retailers obtained)
Unchanged from B2_component_prices.md: Best Buy only. 9600X 279 (possible sale about 206), 9700X 359, 9950X 649 (possible sale about 559), Threadripper 9960X 1,601.37 (Newegg 3,999.99 outlier). Ryzen 5 7600 and 7500F: NOT FOUND (Best Buy search lists a 7600X, no price). Second/third retailers for 9600X, 9700X, 9950X and a second for 9960X: NOT FOUND.

## 5a. 750W Gold ATX 3.1 PSU
| Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| ASRock PRO-750G | Best Buy | 59.49 (range 59.49-91.04) | https://www.bestbuy.com/product/asrock-pro-series-pro-750g-750-w-atx-3-1-compatible-80-plus-gold-certified-power-supply/C34FQFQS35/sku/11500587 | [fetched] |
| Corsair RM750e | Best Buy | 89.99 derived (list 114.99, Save $25) | https://www.bestbuy.com/product/corsair-rme-series-rm750e-80-plus-gold-fully-modular-low-noise-atx-3-1-and-pcie-5-1-power-supply-black/J39QHT23ZX | [fetched] |
| be quiet! Pure Power 13 M 750W | Best Buy | 96.99 | https://www.bestbuy.com/product/be-quiet-pure-power-13-m-750w-atx-3-1-power-supply--80-plus-gold-efficiency--pcie-5-1-gpus--modular--bp026us/CC5VXLQGR6/sku/12529941 | [fetched] |
| MSI MAG A750GL | Best Buy | 97.49 derived (list 118.99, Save $21.50) | https://www.bestbuy.com/product/msi-mag-a750gl-pcie-5-750w-atx-3-1-full-modular-80-plus-gold-gaming-power-supply-black/J3P7TXLPKR/sku/11064145 | [fetched] |
| NZXT Gold Core 750W | Best Buy | 126.49 | https://www.bestbuy.com/product/nzxt-gold-core-750w-atx-3-1-pcie-5-1-80-plus-gold-cybenetics-platinum-fully-modular-power-supply-black/J3GWJHQLRS/sku/11066362 | [fetched] |

## 5b. 1000W Gold ATX 3.1 PSU (2 new + 2 from first pass)
| Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| Fractal Design Ion 3 Gold 1000W | Best Buy | 172.99 (list 213.46) | https://www.bestbuy.com/product/fractal-design-ion-3-gold-1000w-white-80-plus-gold-certified-fully-modular-atx12v-3-1-power-supply-unit-psu/J36XJS4JSY/sku/12609830 | [fetched] |
| MSI MAG A1000GLS | Best Buy | 181.05 | https://www.bestbuy.com/product/msi-mag-a1000gls-pcie5-1000w-atx-3-1-pcie-5-1-ready-full-modular-80-plus-gold-gaming-power-supply-black/J3P7TX6S5V/sku/12045686 | [fetched] |
| Seasonic Core GX-1000 | Best Buy | 172.99 | https://www.bestbuy.com/product/seasonic-core-gx-1000-atx3-1000-w-atx-3-1-80-plus-gold-certified-full-modular-power-supply/J3K9WPVX9Y | [fetched, first pass] |
| 1000W fully modular ATX 3.1 (unbranded title) | Newegg | 143.99 | https://www.newegg.com/p/3C6-0688-02NW7 | [fetched, first pass] |

## 5c. 1600W Platinum/Titanium PSU
| Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| ASRock Phantom PG-1600G (Gold, Cybenetics Platinum) | Best Buy | 215.99 derived (list 245.86, Save $29.87); looks low for 1600W, unconfirmed | https://www.bestbuy.com/product/asrock-phantom-pg-1600g-1600w-80-gold-cybenetics-platinum-full-modular-atx3-1-pcie5-1-dual-12v-2x6-10y-warranty/C34K265TVV/sku/12323268 | [fetched] |
| Seasonic Prime PX 1600W (80+ Platinum) | Best Buy | 539.99 metadata; page says no longer available new | https://www.bestbuy.com/product/seasonic-prime-px-1600w-power-supply/J3K9WPV2F5 | [fetched] |
| Seasonic Prime PX 1600W ATX 3.1 (second SKU) | Best Buy | not opened | https://www.bestbuy.com/product/seasonic-prime-px-1600w-power-supply-atx-3-1-pcie-5-1-12v-2x6-80-platinum-fully-modular-rtx-5090-amd-rx-9000-ai-workstation-black/C344V32X4G | not fetched |

## 6a. Mid-tower ATX airflow case
| Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| Lian Li V100 (white) | Best Buy | 70.49 | https://www.bestbuy.com/product/lian-li-v100-atx-mid-tower-case-rgb-led-tempered-glass-420mm-gpu-support-360mm-radiator-dust-filter-white-v100w-white/J39TC2ZCZ6/sku/12266746 | [fetched] |
| Thermaltake View 390 Air | Best Buy | 91.99 (list 156.99) | https://www.bestbuy.com/product/thermaltake-view-390-air-mid-tower-2x120mm-fans-360mm-rad-420mm-gpu-hidden-connectors-rotatable-slots-black-black/J39ZPC6LXJ/sku/11079080 | [fetched] |
| Phanteks NV5 MK2 | Best Buy | 99.99 (list 120.50) | https://www.bestbuy.com/product/phanteks-nv5-mk2-mid-tower-chassis-with-rgb-tempered-glass-8-fan-slots-black-black/J3Z8XVHP6H/sku/11079213 | [fetched] |
| Corsair 3500X RS-R ARGB | Best Buy | 119.99 | https://www.bestbuy.com/product/corsair-3500x-rs-r-argb-atx-mid-tower-pc-case-black/J39TSCSJL4/sku/6645432 | [fetched] |
| MSI MPG Velox 300R Airflow PZ | Best Buy | 119.99 derived (list 149.99, Save $30) | https://www.bestbuy.com/product/msi-mpg-velox-300r-airflow-pz-atx-mid-tower-pc-case-black/J3P7TX6YCL | [fetched] |

## 6b. Tower air cooler
| Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| Thermalright Peerless Assassin 120 SE ARGB | Best Buy | 39.99 (list 65.10) | https://www.bestbuy.com/product/thermalright-peerless-assassin-120-se-argb-cpu-air-cooler-dual-tl-c12c-s-pwm-fan-for-amd-am4-am5-intel-lga1700-115x-1155-1200-1851-black/J3LPXZY87H | [fetched] |
| Thermalright Peerless Assassin 120 SE V3 | Best Buy | 39.99 | https://www.bestbuy.com/product/thermalright-peerless-assassin-120-se-v3-cpu-air-cooler-6-heat-pipes-aghp-gen-5-0-technology--2000rpm-pwm-120mm-fans-black/J3LPXZP3F5 | [fetched] |
Only 2 listings (a third not fetched).

## 6c. 360mm AIO
| Model | Retailer | Price USD | URL | Tag |
|---|---|---|---|---|
| Thermalright FW360 ARGB (LCD) | Best Buy | 79.99 (list 89.99) | https://www.bestbuy.com/product/thermalright-fw360-argb-cpu-aio-cooler-pc-360-specification-water-cooler-system-ips-lcd-screen-with-320x240-resolution-black/J3LPXZPC3Q | [fetched] |
| Thermaltake TH360 V2 Ultra ARGB (LCD) | Best Buy | 144.38-146.77 (list 164.65); 144.38 used | https://www.bestbuy.com/product/thermaltake-th360-v2-ultra-argb-sync-360mm-aio-liquid-cooler-3x-120mm-argb-pwm-fans-with-2-1-lcd-display-cap-black/J39ZPC9QWX | [fetched] |
| Thermaltake TOUGHLIQUID Ultra 360 | Best Buy | 229.99 | https://www.bestbuy.com/product/thermaltake-toughliquid-ultra-360-aio-liquid-cooler-black/J39ZPC9CR9 | [fetched] |

## 7. Measured power draw
| Config | Measure | Value | Source | Tag / scope |
|---|---|---|---|---|
| RTX PRO 6000 Blackwell Workstation | Whole-system load (avg) | 918.5 W (peak 1,036.3 W) | https://www.storagereview.com/review/nvidia-rtx-pro-6000-workstation-gpu-review-blackwell-architecture-and-96-gb-for-pro-workflows | [fetched] Rig: Threadripper 7980X, ASUS Pro WS TRX50-SAGE, 32GB DDR5-4800, UL Procyon SDXL FP16 test |
| RTX PRO 6000 Blackwell Workstation | Whole-system idle | 152.3 W | same | [fetched] measured right after the workload finished, may not be a settled idle |
| RTX 5060 Ti 16GB | Whole-system idle / load | 105 W / 291 W | https://www.club386.com/nvidia-geforce-rtx-5060-ti-16gb-review-course-correction/ | first pass, Ryzen 9 7950X3D rig; load number unconfirmed |
| RTX 5090 | GPU-only gaming | 572 W avg (Cyberpunk 4K RT), 560 W (A Quiet Place) | https://www.tomshardware.com/pc-components/gpus/nvidia-geforce-rtx-5090-review/8 | first pass, PCAT card-only |
| RTX 5080 | Whole-system | NOT FOUND as numbers. HotHardware and KitGuru give charts only (KitGuru: wall power while running A Plague Tale: Requiem, 4K, 30 min; 5080 about equal to 4080 Super). Spec TBP 360 W | https://hothardware.com/reviews/nvidia-geforce-rtx-5080-blackwell-review?page=5 ; https://www.kitguru.net/components/graphic-cards/dominic-moass/nvidia-rtx-5080-review-efficiency-gains-but-a-performance-letdown/38/ | [fetched] qualitative only |
| RTX 5080 / 5090 / 5060 Ti GPU-only idle | NOT FOUND | | | |
| RTX 5090, 5080 whole-system idle and load | NOT FOUND | | | |

## Summary
Average = mean of the listed price used above (sale price where shown/derived); outliers excluded as stated.

| Item | Average USD | Min | Max | Listings used | Amazon-derived |
|---|---|---|---|---|---|
| DDR5 32GB 2x16 6000 | 494.49 | 379.99 | 569.99 | 4 (+1 outlier excluded) | 0 |
| DDR5 64GB 2x32 6000 | 1,119.66 (3 listings at 6000); 932.32 if the Amazon 5600 kit is included | 370.31 | 1,159.99 | 3 (+1 Amazon 5600) | 1 (5600 kit) |
| DDR5 128GB 2x64 | 1,451.45 (single listing, 5600) | 1,451.45 | 1,451.45 | 1 (+2 excluded) | 0 valid |
| NVMe 1TB | 219.99 | 189.99 | 249.99 | 2 | 0 |
| NVMe 2TB | 449.99 | 369.99 | 579.99 | 3 | 0 |
| B650 ATX | 160.39 | 127.49 | 194.49 | 5 | 0 |
| X870E ATX | 449.99 (bimodal: 190-290 vs 600-720; x16 slots unverified) | 189.99 | 719.99 | 4 | 0 |
| TRX50 | 822.54 | 822.54 | 822.54 | 1 | 0 |
| Ryzen 5 9600X / 9700X / 9950X | 279 / 359 / 649 (Best Buy only) | | | 1 each | 0 |
| Threadripper 9960X | 1,601.37 (Best Buy only) | | | 1 (+1 outlier) | 0 |
| 750W Gold ATX 3.1 PSU | 94.09 | 59.49 | 126.49 | 5 | 0 |
| 1000W Gold PSU | 167.76 | 143.99 | 181.05 | 4 (2 new) | 0 |
| 1600W Platinum PSU | 377.99 (2 listings, one unavailable new, one doubtful; unreliable) | 215.99 | 539.99 | 2 | 0 |
| Mid-tower airflow case | 100.49 | 70.49 | 119.99 | 5 | 0 |
| Air cooler (PA120 SE variants) | 39.99 | 39.99 | 39.99 | 2 | 0 |
| 360mm AIO | 151.45 | 79.99 | 229.99 | 3 | 0 |
