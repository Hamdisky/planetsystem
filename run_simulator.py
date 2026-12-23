"""
run_simulator.py
Convenient entry-point launcher for the Multi-Scale Fictional Sandbox Planet Simulator.
Run with:
    python run_simulator.py
Then open http://localhost:5050 in your browser!
"""

import os
import sys
import webbrowser

# Add planet_sim to path
sim_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'planet_sim')
sys.path.insert(0, sim_dir)

from planet_sim.server import app

if __name__ == '__main__':
    port = 5050
    url = f"http://localhost:{port}"
    print("=" * 70)
    print("  PLanet simulation")
    print(f"  Web Dashboard running locally at: {url}")
    print("  Press CTRL+C to terminate the server.")
    print("=" * 70)
    
    # Try opening default browser
    try:
        webbrowser.open(url)
    except Exception:
        pass
        
    app.run(host='127.0.0.1', port=port, debug=False, threaded=True)
