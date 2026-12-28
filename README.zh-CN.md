![TidyStage 本地文件整理工具](docs/social-preview.png)

# TidyStage

[English](README.md) · [技术架构](docs/architecture.svg) · [恢复机制与限制](docs/recovery.md) · [版本变化](CHANGELOG.md)

**先查看每份文件的去向，再执行整理。** TidyStage 支持按内容去重、分类归档、批量改名和撤回最近一批操作。在本机运行，无须账号和第三方运行库。

## 先用模拟文件试一次

两份 `agenda.txt` 的教室号不同，另有一份 `welcome.txt` 与其中一份完全相同。哪一份该保留？在解压后的源码根目录中运行下面一行。

```sh
python3 -m tidystage demo
```

程序在临时目录中创建 8 份模拟材料。按大小筛选后只需计算 5 份摘要，识别 2 组重复。随后实际暂存 2 份副本，再撤回并逐一核对 8 份原路径和内容。数字只代表这次演示。

如已下载独立程序，运行 `python3 tidystage.pyz demo`。需要 Python 3.8 及以上版本和支持硬链接的本机文件系统。Windows 可把 `python3` 换成 `py`。

也可以将 [独立网页](docs/index.html) 下载到本地，用浏览器打开。右上角可切换中文，改动一个字节观察摘要变化，或一次复验 22 组命令行预览。网页只操作内存中的模拟文件。

<details>
<summary>观看 12 秒演示动图，图中选取 8 份模拟文件中的 3 份</summary>

![两份 204 教室的文件相同，206 教室的文件内容不同。执行暂存再撤回，8 份文件全部通过核对。](docs/demo.gif)

</details>

## 在副本上预览

以下命令不会改动文件。

```sh
python3 -m tidystage dedup ./handover
python3 -m tidystage organize ./handover --recursive
python3 -m tidystage rename ./handover --prefix lab_ --start 10
python3 -m tidystage dedup ./handover --json --summary
```

- **去重**默认扫描子目录。按字节数分组后，对候选文件按 1 MiB 分块计算 SHA-256。同组按路径字典序保留首份。档案归属仍需人工判断。可加 `--no-recursive` 仅看顶层。
- **分类**默认只处理顶层。按小写扩展名归档，无扩展名的文件进入 `no_extension`。递归归档会合并层级，预览会为同批次的目标名称预留位置。
- **改名**按路径排序，保留原目录和末尾扩展名。可设前后缀、起始编号、日期和新主名的字符串替换。
- **隐私**默认输出含相对路径。`--summary` 省略路径、摘要和计划编号。`--ignore 'archive/*' '*.tmp'` 可排除文件名或相对路径符合条件的内容。

## 执行与撤回

使用有备份、没有其他程序同时写入的本地目录。将第一条命令中的 `YOUR_PLAN_ID` 换成刚才的去重计划编号。含 `--apply` 的命令会实际移动文件。

```sh
python3 -m tidystage dedup ./handover --apply --expect YOUR_PLAN_ID
python3 -m tidystage undo ./handover
python3 -m tidystage undo ./handover --apply
```

`--expect` 可选，省略后按重新扫描的结果执行。计划编号用于识别这批操作，不能证明目录内每个字节都未发生变化。**暂存不释放空间**。副本保存在 `.tidystage/held`，日志含路径和内容摘要。撤回时如文件已被修改、替换或原路径被占用，程序会停止，避免覆盖。

## 复验 1,200 份文件

运行 `python3 -B tools/verify_roundtrip.py`，程序会临时生成同名、异名和等长不同内容的文本。对同一批初始文件依次执行去重、归档和重命名，每次执行后都撤回并按原路径和 SHA-256 逐份比对。[本机测试记录](docs/roundtrip.json) 使用小型模拟文件，仅验证正确性，不代表实际业务处理量或速度。

候选版保留 `escape-files` 命令，停用永久删除参数 `--delete`。要安装双命令入口，请在 Python 3.9 及以上版本的全新虚拟环境内运行 `python3 -m pip install .`。用源码演示无须安装。

[参与贡献](CONTRIBUTING.md) · [安全反馈](SECURITY.md) · [MIT 许可](LICENSE)
