# png vs avif benchmark for OSM tiles

To perform this benchmark, you need to have [cavif](https://github.com/kornelski/cavif-rs/releases) installed.

## Results

### Zoom level 6
```
====================================================================================
SUMMARY (zoom = 6)
====================================================================================
Format                              Avg Size        Total Size      vs Original     
------------------------------------------------------------------------------------
Original PNG                        297.33 KB       18.58 MB        baseline        
Re-encoded PNG (no alpha, L9)       307.05 KB       19.19 MB        +3.27%          
AVIF Q=95 S=6 (Fast)                96.24 KB        6.01 MB         -67.63%         
AVIF Q=80 S=4 (Balanced)            28.00 KB        1.75 MB         -90.58%         
AVIF Q=100 S=4 (Lossless)           364.68 KB       22.79 MB        +22.65%         
====================================================================================
```
### Zoom level 12
```
====================================================================================
SUMMARY (zoom = 12)
====================================================================================
Format                              Avg Size        Total Size      vs Original     
------------------------------------------------------------------------------------
Original PNG                        120.91 KB       120.91 MB       baseline        
Re-encoded PNG (no alpha, L9)       150.85 KB       150.70 MB       +24.75%         
AVIF Q=95 S=6 (Fast)                61.83 KB        61.77 MB        -48.86%         
AVIF Q=80 S=4 (Balanced)            21.10 KB        21.08 MB        -82.55%         
AVIF Q=100 S=4 (Lossless)           189.87 KB       189.69 MB       +57.03%         
====================================================================================
```
