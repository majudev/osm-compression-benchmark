#!/usr/bin/env python3
"""
Benchmark AVIF compression on downloaded tiles from tiles/ directory.
Compares:
- Original PNG from server
- Re-encoded PNG (no alpha channel, compression level 9)
- AVIF Q=95 S=6 (Fast)
- AVIF Q=80 S=4 (Balanced)
- AVIF Q=100 S=4 (Lossless)
"""
import subprocess
import time
import statistics
from pathlib import Path
import sys
from PIL import Image

INPUT_DIR = Path("tiles")
OUTPUT_DIR = Path("benchmark_tiles")

def reencode_png(input_path, output_path):
    """Re-encode PNG: remove alpha channel, use compression level 9"""
    try:
        img = Image.open(input_path)

        # Convert to RGB (removes alpha channel)
        if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
            # Create white background
            rgb_img = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            # Paste with alpha mask
            rgb_img.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
            img = rgb_img
        elif img.mode != 'RGB':
            img = img.convert('RGB')

        # Save with maximum compression
        img.save(output_path, 'PNG', optimize=True, compress_level=9)
        return True
    except Exception as e:
        print(f"  Error re-encoding {input_path}: {e}")
        return False

def convert_to_avif(input_path, output_path, quality, speed):
    """Convert PNG to AVIF and measure encoding time"""
    start_time = time.time()
    try:
        cmd = ["cavif", str(input_path), "-o", str(output_path), "-Q", str(quality), "-s", str(speed)]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        elapsed = time.time() - start_time
        return elapsed
    except subprocess.CalledProcessError as e:
        print(f"  Error converting {input_path}: {e.stderr}")
        return None
    except FileNotFoundError:
        print("  Error: cavif command not found. Please install cavif.")
        return None

def calculate_percentile(data, percentile):
    """Calculate percentile of sorted data"""
    if not data:
        return 0
    sorted_data = sorted(data)
    index = int(len(sorted_data) * percentile / 100)
    return sorted_data[index]

def format_bytes(bytes_val):
    """Format bytes as KB or MB appropriately"""
    if bytes_val < 1024 * 1024:
        return f"{bytes_val/1024:.2f} KB"
    else:
        return f"{bytes_val/1024/1024:.2f} MB"

def run_benchmark(zoom_level):
    """Run comprehensive benchmark on tiles from specified zoom level"""
    print(f"\n{'='*90}")
    print(f"COMPREHENSIVE AVIF BENCHMARK - Zoom Level {zoom_level}")
    print(f"{'='*90}\n")

    # Find input tiles
    input_zoom_dir = INPUT_DIR / f"zoom_{zoom_level}"
    if not input_zoom_dir.exists():
        print(f"Error: Input directory {input_zoom_dir} does not exist!")
        print(f"Please run download.py first to download tiles.")
        sys.exit(1)

    tile_files = sorted(input_zoom_dir.glob("tile_*.png"))
    if not tile_files:
        print(f"Error: No PNG tiles found in {input_zoom_dir}")
        sys.exit(1)

    print(f"Found {len(tile_files)} tiles in {input_zoom_dir}\n")

    # Setup output directories
    base_out = OUTPUT_DIR / f"zoom_{zoom_level}"
    original_dir = base_out / "original_png"
    reencoded_dir = base_out / "reencoded_png"
    avif_q95_s6_dir = base_out / "avif_q95_s6"
    avif_q80_s4_dir = base_out / "avif_q80_s4"
    avif_q100_s4_dir = base_out / "avif_q100_s4_lossless"

    for d in [original_dir, reencoded_dir, avif_q95_s6_dir, avif_q80_s4_dir, avif_q100_s4_dir]:
        d.mkdir(parents=True, exist_ok=True)

    # Step 1: Copy original PNGs and get sizes
    print("Step 1: Analyzing original PNG tiles...")
    original_sizes = []
    for tile_file in tile_files:
        original_sizes.append(tile_file.stat().st_size)

    print(f"  Original PNGs: {len(original_sizes)} tiles\n")

    # Step 2: Re-encode PNGs
    print("Step 2: Re-encoding PNGs (removing alpha, compression level 9)...")
    reencoded_sizes = []
    reencoding_count = 0

    for i, tile_file in enumerate(tile_files, 1):
        reenc_path = reencoded_dir / tile_file.name

        if not reenc_path.exists():
            if reencode_png(tile_file, reenc_path):
                reencoding_count += 1

        if reenc_path.exists():
            reencoded_sizes.append(reenc_path.stat().st_size)

        if i % 100 == 0:
            print(f"  Progress: {i}/{len(tile_files)} tiles...")

    print(f"  Re-encoded: {len(reencoded_sizes)} tiles\n")

    # Step 3: Convert to AVIF formats
    avif_configs = [
        (95, 6, avif_q95_s6_dir, "Q=95 S=6 (Fast)"),
        (80, 4, avif_q80_s4_dir, "Q=80 S=4 (Balanced)"),
        (100, 4, avif_q100_s4_dir, "Q=100 S=4 (Lossless)"),
    ]

    avif_results = {}

    for quality, speed, output_dir, label in avif_configs:
        print(f"Step 3: Converting to AVIF {label}...")
        sizes = []
        times = []
        reenc_tiles = sorted(reencoded_dir.glob("tile_*.png"))

        for i, reenc_tile in enumerate(reenc_tiles, 1):
            avif_path = output_dir / (reenc_tile.stem + ".avif")

            if not avif_path.exists():
                elapsed = convert_to_avif(reenc_tile, avif_path, quality, speed)
                if elapsed and avif_path.exists():
                    sizes.append(avif_path.stat().st_size)
                    times.append(elapsed)
            elif avif_path.exists():
                sizes.append(avif_path.stat().st_size)

            if i % 100 == 0:
                print(f"  Progress: {i}/{len(reenc_tiles)} tiles...")

        avif_results[label] = {'sizes': sizes, 'times': times}
        print(f"  Converted: {len(sizes)} tiles\n")

    # Calculate statistics
    print(f"\n{'='*90}")
    print("RESULTS")
    print(f"{'='*90}\n")

    total_original = sum(original_sizes)
    total_reencoded = sum(reencoded_sizes)
    avg_original = statistics.mean(original_sizes) if original_sizes else 0
    avg_reencoded = statistics.mean(reencoded_sizes) if reencoded_sizes else 0

    # Original PNG
    print(f"Original PNG (from server):")
    print(f"  Tiles: {len(original_sizes)}")
    print(f"  Average size: {avg_original:,.0f} bytes ({avg_original/1024:.2f} KB)")
    print(f"  Total size: {total_original:,.0f} bytes ({format_bytes(total_original)})")
    print(f"  \033[1;33m>>> BASELINE: {format_bytes(total_original)} <<<\033[0m\n")

    # Re-encoded PNG
    reduction_pct = (1 - avg_reencoded / avg_original) * 100 if avg_original > 0 else 0
    total_saved = total_original - total_reencoded
    print(f"Re-encoded PNG (no alpha, compression level 9):")
    print(f"  Tiles: {len(reencoded_sizes)}")
    print(f"  Average size: {avg_reencoded:,.0f} bytes ({avg_reencoded/1024:.2f} KB)")
    print(f"  Total size: {total_reencoded:,.0f} bytes ({format_bytes(total_reencoded)})")
    print(f"  Compression vs original: {reduction_pct:.2f}%")
    print(f"  \033[1;32m>>> TOTAL SIZE REDUCTION: -{reduction_pct:.2f}% (saved {format_bytes(total_saved)}) <<<\033[0m\n")

    # AVIF formats
    for label, data in avif_results.items():
        if not data['sizes']:
            continue

        avg_size = statistics.mean(data['sizes'])
        total_size = sum(data['sizes'])
        reduction_pct = (1 - avg_size / avg_original) * 100 if avg_original > 0 else 0
        total_saved = total_original - total_size

        print(f"AVIF {label}:")
        print(f"  Tiles: {len(data['sizes'])}")
        print(f"  Average size: {avg_size:,.0f} bytes ({avg_size/1024:.2f} KB)")
        print(f"  Total size: {total_size:,.0f} bytes ({format_bytes(total_size)})")
        print(f"  Compression vs original PNG: {reduction_pct:.2f}%")
        print(f"  \033[1;32m>>> TOTAL SIZE REDUCTION: -{reduction_pct:.2f}% (saved {format_bytes(total_saved)}) <<<\033[0m")

        if data['times']:
            avg_time = statistics.mean(data['times'])
            p10 = calculate_percentile(data['times'], 10)
            p1 = calculate_percentile(data['times'], 1)
            total_time = sum(data['times'])
            print(f"  Encoding time: avg={avg_time*1000:.1f}ms, 10%={p10*1000:.1f}ms, 1%={p1*1000:.1f}ms, total={total_time:.2f}s")
        print()

    # Summary table
    print(f"{'='*90}")
    print("SUMMARY TABLE")
    print(f"{'='*90}")
    print(f"{'Format':<35} {'Avg Size':<15} {'Total Size':<15} {'vs Original':<15} {'Avg Time':<12}")
    print(f"{'-'*90}")

    print(f"{'Original PNG':<35} {f'{avg_original/1024:.2f} KB':<15} {format_bytes(total_original):<15} {'baseline':<15} {'-':<12}")

    reduction_pct = (1 - avg_reencoded / avg_original) * 100 if avg_original > 0 else 0
    reduction_str = f"-{reduction_pct:.2f}%" if reduction_pct > 0 else f"+{abs(reduction_pct):.2f}%"
    print(f"{'Re-encoded PNG (no alpha, L9)':<35} {f'{avg_reencoded/1024:.2f} KB':<15} {format_bytes(total_reencoded):<15} {reduction_str:<15} {'-':<12}")

    for label, data in avif_results.items():
        if data['sizes']:
            avg_size = statistics.mean(data['sizes'])
            total_size = sum(data['sizes'])
            avg_time = statistics.mean(data['times']) * 1000 if data['times'] else 0
            reduction_pct = (1 - avg_size / avg_original) * 100 if avg_original > 0 else 0
            reduction_str = f"-{reduction_pct:.2f}%" if reduction_pct > 0 else f"+{abs(reduction_pct):.2f}%"
            print(f"{f'AVIF {label}':<35} {f'{avg_size/1024:.2f} KB':<15} {format_bytes(total_size):<15} {reduction_str:<15} {f'{avg_time:.1f}ms':<12}")

    print(f"{'='*90}\n")

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 benchmark_avif.py <zoom_level>")
        print("\nExamples:")
        print("  python3 benchmark_avif.py 12   # Benchmark tiles at zoom level 12")
        print("  python3 benchmark_avif.py 6    # Benchmark tiles at zoom level 6")
        print("\nNote: Tiles must be downloaded first using download.py")
        sys.exit(1)

    zoom_level = int(sys.argv[1])
    run_benchmark(zoom_level)

if __name__ == "__main__":
    main()
