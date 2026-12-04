# OrthoMap

一个极简的正字法映射脚本，根据自定义的配置文件把文本（词、句、段都可以）从一种拼写推导成另一种。

直接点 code -> download zip，解压了用

可以在你的大项目里当成个包来调，也可以当命令行小工具用。

## 文件结构

```
OrthoMap/
  __init__.py   当包来调用的入口，响应 `import OrthoMap`
  start.bat     Windows 下启动的快捷方式
  VERSION.txt   版本号
  engine/       脚本本体/
    load.py       读 languages 里的配置
    rules.py      按规则替换文本
    engine.py     找路，并把上面两步串起来
    cli.py      命令行入口/
  languages/      放配置文件的地方，一个语言一个文件夹
    ja/           示例：日语（两种罗马字和IPA）
    zh-yue/       示例：粤语（标准粤拼和缩短版）
    gd/           示例：苏格兰盖尔语（正字法经过更贴近音系的转写再到IPA）
```

## 用法1：命令行

Windows下双击 `start.bat` 直接用。别的系统作者不懂，但是只要能运行 .py 文件，就直接点开 engine/cli.py，点不开的话在根目录里运行这个命令（前提是装了 python）：

```bash
python -B -m engine
```

## 用法2：在别的项目里调用

把 `OrthoMap` 文件夹放在要用它的项目的根目录里，使用时按这个写：

```python
# 调用
import OrthoMap
<变量名> = OrthoMap()     # 变量名任意起
# 做转换
print(<变量名>.map("<语言>", "<输入层>", "<输出层>", "<输入文本>"))
```

输入/输出层的名字跟 `_meta.yaml` 里写的一致，比如来一条 `print(<变量名>.map("ja", "kunreisiki", "ipa", "tikara"))`，就会输出 `tɕikaɾa`

如果两层之间没有直达的配置文件，脚本也会自己找中间层。比如处理过于复杂的苏格兰盖尔语正字就是从 `ortho` 先到 `phono` 再到 `ipa`。

## 配置的写法

写 yaml 格式的配置文件要注意空格和 tab 缩进的数量！

languages/ 下面，每个语言一个文件夹。文件夹名就是语言 id（建议使用 ISO 639-1，必要时加上 ISO 639-3 ）。

文件夹里必须放一个`_meta.yaml` ，在里面列出要有哪些拼写方案之间的转换（可以包括若干正字法、转写、底层 IPA 等任何内容），作为一种“层”或者“节点”、每个方案所使用的字母表，以及用来让规则不要写得太长的字母分组标签（映射规则里调用时写 `$标签` ）。`casefold: true` 时，转换前先把输入给统一改成小写。`_meta.yaml` 内容的例子：

```yaml
name: "日语"
casefold: true
nodes:
  ipa:        {label: "IPA", inventory: [...]}
  kunreisiki: {label: "训令式罗马字", inventory: [...]}
classes:
  bilabial: [b, p, m]
```

然后每个映射规则写一个 .yaml，从某一层拼写到另一层拼写。文件名随便起，起作用的是里面 `direction` 这一项。要反向转换，就再写一个方向相反的文件，因为脚本并不默认两个拼写之间可以双向推导。

```yaml
direction: kunreisiki -> ipa
rules:
  s:
    - {to: ɕ, before: i}
    - {to: s}
  y:
    - {to: j}
```

同一个符号写了好几条时，先写的先生效，所以上面转 ipa 的例子里列表 `s:` 的内容就相当于在实现这个（用 SPE 式的写法）：

```
/s/ → [ɕ] / _i
      [s] elsewhere
```

以下是所有可以加的字段：

|  字段  |  意思  |
|------|------|
| `to` | 要变成什么。只写`""` 里面什么都不写表示删掉 |
| `before` | 右边紧挨的字母/组合 |
| `after` | 左边紧挨的字母/组合 |
| `not_before` | 字面意思。不能跟 `before` 同时出现 |
| `not_after` | 字面意思。不能跟 `after` 同时出现 |
| `before_seq` | 不只看紧挨的字母/组合，而是看右边依次数的多个，从近到远 |
| `after_seq` | 不只看紧挨的字母/组合，而是看左边依次数的多个，从近到远 |

而字段的键值（冒号后的内容）可以是：
* 一个具体的字母/字母组合
* `$分组标签名`
* `.` （字母表里有的任何一位字母/字母组合）
* `"#"` （词的前/后边界，必须加引号）

`.` 是用于 `before_seq` 和 `after_seq` ，如 `before_seq: [., u]` 表示“后面的后面是u”这个情况，至于后面第一个是什么不用管，如果要管，比如“后面是辅音，且后面的后面是u，且u在词末”，就在 `_meta.yaml` 里定义辅音标签（如 "C"），然后 `before_seq: [$C, u, "#"]`。

当然 `inventory` 里记得把固定的字母组合、分组标签都写进去，比如 `tɕ`、`ng`。脚本在切的时候优先看长的字符串，并不会给拆开。
