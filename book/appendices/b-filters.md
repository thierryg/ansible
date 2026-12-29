---
id: B
title: Jinja2 filters by use case
---

# Missing and optional values

The expressions are tested by `examples/filters/site.yml`. In them, `users` is `[{name: ana, uid: 1000}, {name: bo, uid: 1001}]`, and `port` is undefined. The sign ⏎ stands for a new line. Backslashes are written as in a YAML value between **double** quotes; the same form works in `when` and `that`.

| Need | Expression | Result |
|---|---|---|
| Default if undefined | `port \| default(22)` | `22` |
| Default if empty too | `'' \| default('none', true)` | `none` |
| Fail with a clear message | `port \| mandatory('set port')` | error: set port |
| Choose between two values | `true \| ternary('on', 'off')` | `on` |

---

# Lists

| Need | Expression | Result |
|---|---|---|
| Unique, sorted | `[3, 1, 3] \| unique \| sort` | `[1, 3]` |
| Flatten | `[1, [2, [3]]] \| flatten` | `[1, 2, 3]` |
| Difference (its order is not stable) | `['a', 'b', 'c'] \| difference(['b']) \| sort` | `['a', 'c']` |
| Intersection | `['a', 'b'] \| intersect(['b', 'z'])` | `['b']` |
| Pairs | `['a', 'b'] \| zip([1, 2]) \| list` | `[['a', 1], ['b', 2]]` |
| Cartesian product | `['a', 'b'] \| product([1, 2]) \| length` | `4` |
| Groups of n | `[1, 2, 3] \| batch(2) \| list` | `[[1, 2], [3]]` |
| Minimum of a field | `[{'n': 2}, {'n': 1}] \| min(attribute='n')` | `{'n': 1}` |

---

# Select and transform

| Need | Expression | Result |
|---|---|---|
| One field of each item | `users \| map(attribute='name') \| list` | `['ana', 'bo']` |
| Keep items by test | `users \| selectattr('uid', 'gt', 1000) \| map(attribute='name') \| list` | `['bo']` |
| Remove items by pattern | `['a.conf', 'b.bak'] \| reject('match', '.*bak$') \| list` | `['a.conf']` |
| Apply a filter to each item | `['a', 'b'] \| map('upper') \| list` | `['A', 'B']` |
| Regular expression on each item | `['web1'] \| map('regex_replace', '$', '.lan') \| list` | `['web1.lan']` |
| Sort by field | `users \| sort(attribute='uid', reverse=true) \| map(attribute='name') \| first` | `bo` |

---

# Dictionaries

| Need | Expression | Result |
|---|---|---|
| To a list | `{'a': 1} \| dict2items` | `[{'key': 'a', 'value': 1}]` |
| From a list | `[{'key': 'a', 'value': 1}] \| items2dict` | `{'a': 1}` |
| Merge | `{'a': 1} \| combine({'b': 2})` | `{'a': 1, 'b': 2}` |
| Merge at all levels | `{'a': {'x': 1}} \| combine({'a': {'y': 2}}, recursive=true)` | `{'a': {'x': 1, 'y': 2}}` |
| From two lists | `dict(['a', 'b'] \| zip([1, 2]))` | `{'a': 1, 'b': 2}` |

---

# Text

| Need | Expression | Result |
|---|---|---|
| Extract with a group | `'v2.22.1' \| regex_search('v([0-9]+)', '\\1') \| first` | `2` |
| All matches | `'a1b22' \| regex_findall('[0-9]+')` | `['1', '22']` |
| Escape for a pattern | `'a.b' \| regex_escape` | `a\.b` |
| Quote for a shell | `'a b' \| quote` | `'a b'` |
| Split | `'a,b' \| split(',')` | `['a', 'b']` |
| Indent a block | `'a\nb' \| indent(2)` | `a⏎  b` |
| Add a comment sign | `'x' \| comment` | `#⏎# x⏎#` |

---

# Formats and encoding

| Need | Expression | Result |
|---|---|---|
| To JSON | `{'a': 1} \| to_json` | `{"a": 1}` |
| From YAML | `'a: [1, 2]' \| from_yaml` | `{'a': [1, 2]}` |
| Base64 | `'abc' \| b64encode` | `YWJj` |
| Checksum | `'abc' \| hash('sha256') \| truncate(8, true, '')` | `ba7816bf` |
| Readable size | `1536 \| human_readable` | `1.50 KB` |
| Size to bytes | `'2K' \| human_to_bytes` | `2048` |

---

# Versions, paths, addresses, dates

| Need | Expression | Result |
|---|---|---|
| Compare versions | `'2.9' is version('2.22', '<')` | `True` |
| File name | `'/etc/ssh/sshd_config' \| basename` | `sshd_config` |
| Directory | `'/etc/ssh/sshd_config' \| dirname` | `/etc/ssh` |
| Remove an extension | `'app.tar.gz' \| splitext \| first` | `app.tar` |
| Format a date | `'%Y-%m-%d' \| strftime(0, utc=true)` | `1970-01-01` |
| Stable random number | `60 \| random(seed='web1') == 60 \| random(seed='web1')` | `True` |

---

# Secrets

| Need | Expression | Result |
|---|---|---|
| Password hash (a fixed salt keeps it stable) | `'x' \| password_hash('sha512', 'saltsalt') \| regex_search('^[$]6[$]rounds=[0-9]+')` | `$6$rounds=656000` |
| Mask a value in the output | `token \| register_secret` | the same value, masked in the output |
| Mask the known secrets in a text | `text \| mask_secrets` | text with `$REDACTED$` |

---

# Useful tests

| Test | True when |
|---|---|
| `x is defined` | The variable exists |
| `result is changed`, `failed`, `skipped`, `succeeded` | State of a registered result |
| `result is reachable` | The connection worked |
| `path is exists`, `file`, `directory`, `link` | On the **control node** |
| `x is match('a')` | The pattern matches at the start |
| `x is search('a')` | The pattern matches anywhere |
| `list is contains(x)` | For use with `selectattr` |
| `x is truthy`, `falsy` | Explicit conversion, needed since 2.19 for non-boolean values |
| `x is vault_encrypted` | The value is a vault text |
