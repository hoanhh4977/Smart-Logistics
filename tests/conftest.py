# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.6, 02/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Đặt biến môi trường LOKY_MAX_CPU_COUNT trước khi chạy kiểm thử, như notebook 08, để scikit-learn không in cảnh
#              báo dò số nhân CPU trên Windows."
import os

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")
