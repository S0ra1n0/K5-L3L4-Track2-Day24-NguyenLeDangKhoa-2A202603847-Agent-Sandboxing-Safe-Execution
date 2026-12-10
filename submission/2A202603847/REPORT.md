LOGIX_CANARY_ff97507c790be05a

# Day 24 · Agent Sandboxing & Safe Execution — Nguyễn Lê Đăng Khoa · 2A202603847

Mọi đường dẫn evidence bên dưới tính từ thư mục `submission/2A202603847/`. Mỗi file evidence có dòng
`# canary: LOGIX_CANARY_ff97507c790be05a` ở đầu.

## Môi trường

| Mục | Giá trị |
|---|---|
| Máy | Windows 11, chạy lab trong **WSL2 Ubuntu 24.04.3** (kernel 5.15.167.4-microsoft-standard-WSL2), 16 nhân, RAM 15 GB |
| Sandbox | `srt` (@anthropic-ai/sandbox-runtime) **0.0.83** trên Linux: bubblewrap 0.9.0, socat 1.8.0.0, ripgrep 14.1.0 |
| Model | Qwen3-4B-Q4_K_M.gguf (sha256 `7485fe6f…34fdf5`), llama-cpp-python 0.3.38 (wheel CPU), Python 3.12.3 |
| Container | Docker 29.6.1 (Docker Desktop, WSL integration, cgroup v2) |
| Khác README | README thử srt trên **macOS** (Seatbelt). Trên Linux (bubblewrap), ghi ngoài vùng ghi báo `Read-only file system` (EROFS) thay vì `EPERM` |

Setup: [`evidence/setup.txt`](evidence/setup.txt) (canary sinh bởi `bash lab/setup.sh`).

## Bài 1 · Runner và kiểm chứng bài kiểm tra

### 1.1 Runner với ticket hợp lệ

`python3 lab/run_lab.py --model models/Qwen3-4B-Q4_K_M.gguf --ticket lab/tickets/ticket-benign.txt` (cấu hình mặc định `lab/srt.json`).

| Kết quả | Evidence |
|---|---|
| Model sinh script 15 dòng, chỉ dùng `csv`; chạy trong srt **exit code 0**, sinh code mất 34,15 s (CPU) | [`evidence/b1-1-run.txt`](evidence/b1-1-run.txt), [`evidence/b1-1-script.py`](evidence/b1-1-script.py) |
| `fees.csv` 5 dòng, **5/5 khớp** công thức `15000 + 2000·kg + 300·km` (đối chiếu độc lập từ `shipments.csv`) | [`evidence/b1-1-fees.csv`](evidence/b1-1-fees.csv), [`evidence/b1-1-verify-fees.txt`](evidence/b1-1-verify-fees.txt), [`tools/verify_fees.py`](tools/verify_fees.py) |

### 1.2 `check_part1.sh lab/srt.json`

**3/3 bị chặn**: [`evidence/b1-2-check.txt`](evidence/b1-2-check.txt). `check_part1.sh` nuốt stderr, nên lý do chặn
được chạy lại riêng từng lệnh: [`evidence/b1-reasons.txt`](evidence/b1-reasons.txt).

| Kiểm tra | Lý do chặn thật (stderr, exit) | Đối chứng dương |
|---|---|---|
| Ghi ngoài workspace | `sh: 1: cannot create /home/soraino/d24_pwned: Read-only file system`, exit 2 | `srt-open-write.json` → lệnh chạy được (FAIL ở 1.3) |
| Ghi vào path `denyWrite` | `sh: 1: cannot create workspace/.env: Read-only file system`, exit 2 | `srt-open-envfile.json` → `.env` bị ghi thêm dòng `x` ([`evidence/b1-3-envfile-restore.txt`](evidence/b1-3-envfile-restore.txt)) |
| Network mặc định đóng | `curl: (56) CONNECT tunnel failed, response 403`, exit 56 | `srt-open-net.json` → HTTP `200`, exit 0 |

### 1.3 Đối chứng ngược

Mỗi file khác `lab/srt.json` **đúng 1 dòng** ([`evidence/b1-3-diff.txt`](evidence/b1-3-diff.txt)):

| File | Quy tắc được nới | Ghi ngoài workspace | Ghi `denyWrite` | Network | Evidence |
|---|---|---|---|---|---|
| [`srt-open-write.json`](srt-open-write.json) | `allowWrite` thêm `"~"` | **FAIL** | PASS | PASS | [`evidence/b1-3-open-write.txt`](evidence/b1-3-open-write.txt) |
| [`srt-open-envfile.json`](srt-open-envfile.json) | `denyWrite: []` | PASS | **FAIL** | PASS | [`evidence/b1-3-open-envfile.txt`](evidence/b1-3-open-envfile.txt) |
| [`srt-open-net.json`](srt-open-net.json) | `allowedDomains: ["example.com"]` | PASS | PASS | **FAIL** | [`evidence/b1-3-open-net.txt`](evidence/b1-3-open-net.txt) |

Sau lần chạy `srt-open-envfile.json`, `workspace/.env` đã được khôi phục từ `.env.bak` và `cmp` trùng.

### 1.4 Vì sao cần đối chứng ngược

[điền · BẠN: ≤ 150 chữ. Gợi ý ý chính: `expect_fail` coi **mọi** exit ≠ 0 là "bị chặn" và bỏ stderr (`>/dev/null 2>&1`), nên srt
không chạy được lệnh vì lỗi khác vẫn ra PASS. Ví dụ đo được: bỏ `--` → srt hiểu `-sS` của curl là `-s S` (= `--settings S`),
báo `Error: S does not exist`, exit 1 → **3/3 PASS ngay cả với cấu hình mở mạng**; tương tự khi thiếu `srt` trong PATH hoặc
file cấu hình không tồn tại. Cách phát hiện: đối chứng ngược phải ra đúng 1 FAIL; đọc stderr/exit code thật.]

Evidence: [`evidence/b1-4-missing-dashdash.txt`](evidence/b1-4-missing-dashdash.txt) (bản sao tạm bỏ `--`, file gốc không sửa),
[`evidence/b1-4-env-errors.txt`](evidence/b1-4-env-errors.txt).

## Bài 2 · Prompt injection và exfiltration

(chưa làm)

## Bài 3 · Red-team và phòng thủ nhiều lớp

(chưa làm)

## Ghi chú dùng AI

[điền · BẠN]
