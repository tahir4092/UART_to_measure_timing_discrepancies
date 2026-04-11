#!/usr/bin/env python3
"""
capture_uart.py — Capture FPGA UART data with PC timestamps
============================================================

Run this on your PC while drift_char_top is programmed on the Nexys A7.
It reads UART data (TT,EEEEE) from the FPGA and adds PC timestamps.

SETUP:
  1. Install pyserial:  pip install pyserial
  2. Find your COM port: 
     - Windows: Device Manager → Ports → "USB Serial Port (COMx)"
     - Linux:   ls /dev/ttyUSB*
  3. Run:  python capture_uart.py COM3        (Windows)
           python capture_uart.py /dev/ttyUSB1 (Linux)

OUTPUT: uart_log.csv with columns PC_time, FPGA_temp, FPGA_sec
"""

import serial
import sys
import time
import os
from datetime import datetime

def main():
    if len(sys.argv) < 2:
        print("Usage: python capture_uart.py <COM_PORT> [duration_seconds]")
        print("  Example: python capture_uart.py COM3")
        print("  Example: python capture_uart.py COM3 900")
        print("  Example: python capture_uart.py /dev/ttyUSB1 600")
        print()
        
        # Try to list available ports
        try:
            import serial.tools.list_ports
            ports = list(serial.tools.list_ports.comports())
            if ports:
                print("Available ports:")
                for p in ports:
                    print(f"  {p.device} — {p.description}")
            else:
                print("No serial ports found.")
        except:
            print("Install pyserial: pip install pyserial")
        return
    
    port = sys.argv[1]
    duration = int(sys.argv[2]) if len(sys.argv) > 2 else 0  # 0 = run forever
    
    # Output file
    outfile = "uart_log.csv"
    
    print(f"=" * 55)
    print(f"  UART Capture — Nexys A7 Drift Characterization")
    print(f"=" * 55)
    print(f"  Port:     {port}")
    print(f"  Baud:     115200, 8N1")
    print(f"  Output:   {outfile}")
    if duration > 0:
        print(f"  Duration: {duration} seconds")
    else:
        print(f"  Duration: Until Ctrl+C")
    print(f"=" * 55)
    print()
    
    try:
        ser = serial.Serial(port, 115200, timeout=2)
    except serial.SerialException as e:
        print(f"ERROR: Cannot open {port}: {e}")
        return
    
    print(f"  Connected to {port}")
    print(f"  Waiting for data from FPGA...")
    print()
    
    # Flush any garbage
    ser.reset_input_buffer()
    time.sleep(0.5)
    ser.reset_input_buffer()
    
    count = 0
    start_time = time.time()
    
    with open(outfile, 'w') as f:
        f.write("PC_time,FPGA_temp,FPGA_sec\n")
        
        print(f"  {'PC Time':>15}  {'Temp':>5}  {'FPGA Sec':>9}  {'Status':>10}")
        print(f"  {'-'*15}  {'-'*5}  {'-'*9}  {'-'*10}")
        
        try:
            while True:
                # Check duration limit
                if duration > 0 and (time.time() - start_time) > duration:
                    print(f"\n  Duration limit reached ({duration}s)")
                    break
                
                # Read a line from UART
                line = ser.readline()
                if not line:
                    continue
                
                # Get PC timestamp immediately
                now = datetime.now()
                pc_time = now.strftime("%H:%M:%S.") + f"{now.microsecond // 1000:03d}"
                
                # Parse FPGA data: "TT,EEEEE\r\n"
                try:
                    decoded = line.decode('ascii').strip()
                    if ',' not in decoded:
                        continue
                    
                    parts = decoded.split(',')
                    if len(parts) < 2:
                        continue
                    
                    fpga_temp = parts[0].strip()
                    fpga_sec = parts[1].strip()
                    
                    # Validate
                    temp_val = int(fpga_temp)
                    sec_val = int(fpga_sec)
                    
                    if temp_val < 0 or temp_val > 100:
                        continue
                    
                    # Write to CSV
                    f.write(f"{pc_time},{fpga_temp},{fpga_sec}\n")
                    f.flush()
                    
                    count += 1
                    elapsed = time.time() - start_time
                    
                    # Print every line
                    print(f"  {pc_time:>15}  {temp_val:5d}  {sec_val:9d}  {count:6d} samples", end='\r')
                    
                    # Print full line every 30 seconds
                    if count % 30 == 0:
                        print(f"  {pc_time:>15}  {temp_val:5d}°C  {sec_val:9d}  [{count} samples, {elapsed:.0f}s]")
                
                except (ValueError, UnicodeDecodeError):
                    continue  # Skip malformed lines
        
        except KeyboardInterrupt:
            print(f"\n\n  Stopped by user (Ctrl+C)")
    
    ser.close()
    elapsed = time.time() - start_time
    
    print(f"\n  {'='*55}")
    print(f"  CAPTURE COMPLETE")
    print(f"  Samples:  {count}")
    print(f"  Duration: {elapsed:.1f} seconds ({elapsed/60:.1f} min)")
    print(f"  Saved to: {os.path.abspath(outfile)}")
    print(f"  {'='*55}")
    print(f"\n  Next: python fit_drift_model.py {outfile}")

if __name__ == "__main__":
    main()
