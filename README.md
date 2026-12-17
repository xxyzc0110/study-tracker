# study-tracker

一个零依赖的命令行学习打卡工具，用来记录每天的学习时长、按科目看投入分布、跟踪连续打卡天数。

备考期间我在纸上记时间，月底一算发现根本对不上账，于是写了这个小工具：一条命令记一笔，随时能看到「这周到底学了多少小时、偏科偏在哪」。

## 特性

- 记录学习时长，可绑定科目、日期和备注
- 统计最近 N 天的累计时长、日均、科目占比（带文字柱状图）
- 连续打卡天数与历史最长连续记录
- 一键导出 CSV，方便丢进 Excel 画图
- 纯标准库实现，不需要安装任何第三方依赖

## 环境要求

Python 3.10 及以上。

## 快速开始

```bash
git clone git@github.com:xxyzc0110/<repo>.git
cd <repo>
```

不安装也能直接运行：

```bash
python -m study_tracker log 90 -s 408 -n "数据结构 图论"
```

想用 `study-tracker` 这个短命令，安装一下即可：

```bash
pip install -e .
study-tracker log 90 -s 408
```

## 用法

记录一次学习（时长必填，单位分钟）：

```bash
python -m study_tracker log 90 -s 数学 -n "高数 极限"
python -m study_tracker log 45 -s 英语 -d 2026-12-16
```

查看最近记录：

```bash
python -m study_tracker list -n 5
```

统计最近 7 天（也可以用 `--days 30` 看整月）：

```bash
python -m study_tracker stats --days 7
```

查看连续打卡：

```bash
python -m study_tracker streak
```

查看今天学了什么（按科目拆分）：

```bash
python -m study_tracker today
```

导出 CSV：

```bash
python -m study_tracker export study.csv
```

## 输出示例

```text
$ python -m study_tracker stats --days 7
统计区间：最近 7 天
累计时长：18小时30分
打卡天数：5 天
日均时长：3小时42分（只算打卡日）
最长连续：4 天

科目分布：
  数学      8小时0分      43.2%  ████████
  408       6小时30分     35.1%  ███████
  英语      4小时0分      21.6%  ████

每日明细：
  12-11  4小时0分
  12-12  3小时30分
  12-13  5小时0分
  12-15  3小时0分
  12-16  3小时0分
```

## 数据存储

默认写到 `~/.study_tracker/records.json`，纯文本、可以直接看、也可以手动改。想换位置用 `--data`：

```bash
python -m study_tracker --data ./my-records.json log 60 -s 408
```

写入采用「先写临时文件再原子替换」，中途断电不会留下半截损坏的 JSON。

## 项目结构

```text
study_tracker/
├── cli.py        # 命令行参数解析与各子命令实现
├── storage.py    # JSON 读写、字段校验
└── stats.py      # 时长聚合、科目分布、连续打卡
tests/
├── test_cli.py
├── test_stats.py
└── test_storage.py
```

## 测试

```bash
python -m unittest discover -s tests -v
```

## License

MIT
