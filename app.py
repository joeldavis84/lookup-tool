import os
import csv
import re
import subprocess
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

def lookup_mac(mac_input):
    # Normalize MAC to OUI format (XX:XX:XX)
    clean_mac = re.sub(r'[^a-fA-F0-9]', '', mac_input)[:6].upper()
    if len(clean_mac) < 6:
        return "Invalid MAC format"

    oui_path = os.path.join(DATA_DIR, 'oui.csv')
    if not os.path.exists(oui_path):
        return "oui.csv not found in data directory"

    with open(oui_path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        for row in reader:
            # IEEE CSV format usually: Registry, Assignment, Organization Name
            if len(row) >= 3 and row[1] == clean_mac:
                return row[2]
    return "Unknown Vendor"

def lookup_pci(vendor_id, device_id=None):
    pci_path = os.path.join(DATA_DIR, 'pci.ids')
    if not os.path.exists(pci_path):
        return "pci.ids not found in data directory"

    v_id = vendor_id.lower().strip()
    d_id = device_id.lower().strip() if device_id else None
    
    vendor_name = "Unknown Vendor"
    device_name = "Unknown Device"
    
    current_vendor = None
    
    with open(pci_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            
            # Vendor lines have no leading whitespace
            if re.match(r'^[0-9a-fA-F]{4}', line):
                parts = line.split(maxsplit=1)
                if parts[0] == v_id:
                    vendor_name = parts[1].strip()
                    current_vendor = v_id
                else:
                    current_vendor = None
            
            # Device lines start with one tab
            elif line.startswith('\t') and not line.startswith('\t\t') and current_vendor == v_id:
                parts = line.strip().split(maxsplit=1)
                if d_id and parts[0] == d_id:
                    device_name = parts[1].strip()
                    break

    return f"{vendor_name} / {device_name}" if d_id else vendor_name

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/lookup', methods=['POST'])
def api_lookup():
    type = request.json.get('type')
    query = request.json.get('query')
    
    if type == 'mac':
        result = lookup_mac(query)
    elif type == 'pci':
        # Expecting "vendor:device"
        parts = query.split(':')
        v = parts[0]
        d = parts[1] if len(parts) > 1 else None
        result = lookup_pci(v, d)
    elif type == 'whois':
        try:
            # Using the system 'whois' command as the upstream service
            # Ensure 'whois' is installed on your host (apt install whois)
            output = subprocess.check_output(['whois', query], stderr=subprocess.STDOUT, timeout=10)
            result = output.decode('utf-8')
        except Exception as e:
            result = f"Error performing WHOIS: {str(e)}"
    else:
        result = "Invalid Request"
        
    return jsonify({'result': result})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
