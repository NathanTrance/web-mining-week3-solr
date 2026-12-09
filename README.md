# Web Mining – Week 03: Introduction to Apache Solr

> 🇻🇳 **Cho các bạn trong lớp:** hướng dẫn cài đặt và làm toàn bộ Exercise 0–7 của tuần 3.
> Bắt đầu từ **[tutorial/TUTORIAL.md](tutorial/TUTORIAL.md)** (có ảnh chụp màn hình và kết quả thật).
> Muốn chạy tự động từng bài thì dùng các script trong **[code/](code/README.md)**.

Installation guide, runnable code and a step-by-step tutorial for every exercise in the
Week 3 lecture (Apache Solr, Exercises 0–7). Everything was run for real with
**Solr 10.1.0 + OpenJDK 21**, and the outputs are in [`tutorial/logs/`](tutorial/logs/).

| Folder | Contents |
|---|---|
| [`tutorial/`](tutorial/TUTORIAL.md) | **`TUTORIAL.md`**: install guide + Exercises 0–7, with commands, real outputs, 30 Admin UI screenshots, troubleshooting |
| [`code/`](code/README.md) | One folder per exercise (`run.sh` + Python), plus setup scripts in `00_setup/` |

## Requirements
- **Java 21+** (Solr 10 does not start on Java 17 or older)
- **Python 3** with `requests` (`pip install requests`), only needed for the scripts
- **bash**: any terminal on Linux/macOS; on Windows use **Git Bash** (it comes with [Git for Windows](https://git-scm.com/download/win))

## Quick start
```bash
git clone https://github.com/NathanTrance/web-mining-week3-solr.git
cd web-mining-week3-solr
bash code/00_setup/install_solr.sh      # downloads Solr 10.1.0 into ./solr (≈270 MB)
bash code/00_setup/check_env.sh         # checks Java 21, Python, Solr
bash code/ex0_five_minutes/run.sh       # then ex1 ... ex7, in order
bash code/00_setup/stop_all.sh          # stop everything when done
```

Only want to install Solr by hand? See the **Installation** section of
[TUTORIAL.md](tutorial/TUTORIAL.md#installation). It takes three steps: Java 21, download, `bin/solr start`.

Official docs: <https://solr.apache.org/guide/solr/latest/getting-started/>
