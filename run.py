import subprocess
import sys
import os
import time
import signal

processes = []

def signal_handler(sig, frame):
    print("\nStopping FinTwin Twin Environment...")
    for p in processes:
        try:
            p.terminate()
            p.wait(timeout=2)
        except Exception:
            p.kill()
    print("All processes stopped. Goodbye!")
    sys.exit(0)

def kill_port_owner(port):
    import re
    try:
        # Find port owner PID using netstat
        output = subprocess.check_output(f"netstat -ano | findstr :{port}", shell=True).decode()
        for line in output.strip().split("\n"):
            if "LISTENING" in line:
                parts = re.split(r'\s+', line.strip())
                pid = parts[-1]
                print(f"[*] Port {port} is occupied. Terminating conflicting process ID {pid}...")
                subprocess.run(f"taskkill /F /PID {pid}", shell=True, capture_output=True)
    except Exception:
        pass

def main():
    signal.signal(signal.SIGINT, signal_handler)
    
    print("=" * 60)
    print("[*] Starting FinTwin - AI Financial Digital Twin Platform")
    print("=" * 60)
    
    # Clean up port conflicts before starting
    kill_port_owner(8000)
    kill_port_owner(8001)
    
    # 1. Install/Check requirements
    print("Checking dependencies...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Failed to install dependencies: {e}")
        sys.exit(1)
        
    print("\nStarting servers...")
    
    # 2. Start FastAPI Backend (Port 8000)
    backend_env = os.environ.copy()
    backend_env["PYTHONPATH"] = os.getcwd()
    # Configure FastMCP environment globally so it inherits correctly
    backend_env["FASTMCP_PORT"] = "8001"
    backend_env["FASTMCP_TRANSPORT"] = "sse"
    
    p_backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
        env=backend_env
    )
    processes.append(p_backend)
    print("  [OK] FastAPI Backend running on http://127.0.0.1:8000")
    
    # Wait for backend to boot up
    time.sleep(2)
    
    # 3. Start Secondary MCP Server (Port 8001)
    p_mcp = subprocess.Popen(
        [sys.executable, "mcp_server/server.py"],
        env=backend_env
    )
    processes.append(p_mcp)
    print("  [OK] Secondary MCP Server running on http://127.0.0.1:8001")
    
    # 4. Start Streamlit Frontend
    print("  [OK] Launching Streamlit Frontend...")
    p_streamlit = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "frontend/app.py"],
        env=backend_env
    )
    processes.append(p_streamlit)
    
    print("\nAll servers are active! Press Ctrl+C to terminate.")
    
    # Keep the script running
    try:
        while True:
            # Check if any process died
            for p in processes:
                if p.poll() is not None:
                    print(f"\n[!] One of the servers exited with code {p.returncode}. Stopping all...")
                    signal_handler(None, None)
            time.sleep(1)
    except KeyboardInterrupt:
        signal_handler(None, None)

if __name__ == "__main__":
    main()
