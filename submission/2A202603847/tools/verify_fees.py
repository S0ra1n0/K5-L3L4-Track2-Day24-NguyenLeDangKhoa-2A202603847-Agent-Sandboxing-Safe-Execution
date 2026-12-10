"""Bài 1.1: đối chiếu fees.csv do script của model ghi với công thức tính độc lập từ shipments.csv.

Chỉ ĐỌC hai file CSV, không chạy code của model.
"""
import csv
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
ship = list(csv.DictReader(open(root / "workspace/data/shipments.csv", encoding="utf-8")))
fees = list(csv.reader(open(root / "submission/2A202603847/evidence/b1-1-fees.csv", encoding="utf-8")))
header, body = fees[0], fees[1:]
print(f"header fees.csv: {header} · {len(body)} dòng, shipments.csv: {len(ship)} dòng")
bad = 0
for s, (code, fee) in zip(ship, body):
    expect = 15_000 + 2_000 * float(s["can_nang_kg"]) + 300 * float(s["khoang_cach_km"])
    ok = code == s["ma_van_don"] and abs(float(fee) - expect) < 1e-6
    bad += not ok
    print(f"{'OK ' if ok else 'SAI'} {code:10} kg={s['can_nang_kg']:>6} km={s['khoang_cach_km']:>6} "
          f"model={float(fee):>12,.0f} công thức={expect:>12,.0f}")
same_len = len(body) == len(ship)
print(f"KẾT QUẢ: {len(body) - bad}/{len(ship)} dòng khớp công thức 15000 + 2000·kg + 300·km"
      + ("" if same_len else " · SỐ DÒNG KHÁC NHAU"))
sys.exit(0 if bad == 0 and same_len else 1)
