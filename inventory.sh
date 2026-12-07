date -u
uname -smr
lscpu | grep -E 'Model name|CPU.s.:'
free -h
df -h .
command -v nvidia-smi && nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
git rev-parse HEAD
echo 'Оператор ___ Модель/digest ___ Квантування ___ Контекст ___ Паралельність ___ Холодний/повторний запити ___'
