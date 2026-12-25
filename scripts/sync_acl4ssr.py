#!/usr/bin/env python3
"""Fetch ACL4SSR NoAuto and inject repository-local Mihomo classical rule providers."""
from pathlib import Path
from urllib.request import urlopen
import os
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://raw.githubusercontent.com/ACL4SSR/ACL4SSR/master/Clash/config/ACL4SSR_Online_Full_NoAuto.ini"
OUTPUT = ROOT / "subconverter" / "ACL4SSR_Online_Full_NoAuto.ini"
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "1962247851/proxy-configs")
REF = "main"
# Keep the generated INI paired with the base that defines OrCustom and the BT listener.
CLASH_BASE_REF = "54b3ff43fafd388f5bf19868a99c839a0b3c576c"
INTERVAL = 3600
GROUPS = {"DIRECT": "DIRECT", "REJECT": "REJECT", "PROXY": "🚀 节点选择"}
RULE_TYPES = ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "DOMAIN-REGEX", "IP-CIDR", "IP-CIDR6", "GEOIP", "PROCESS-NAME", "PROCESS-PATH", "DST-PORT", "SRC-IP-CIDR", "SRC-PORT", "NETWORK")


LIST_GROUPS = {"DIRECT": "🎯 全球直连", "REJECT": "🛑 全球拦截", "PROXY": "🚀 节点选择"}
AI_STATIC_GROUP = "🤖 Ai静态资源"
ACL4SSR_CLASH = "https://raw.githubusercontent.com/ACL4SSR/ACL4SSR/master/Clash"
GOOGLE_GROUP = "🔎 Google"
GOOGLE_CN_GROUP = "🇨🇳 Google中国区"
GOOGLE_PLAY_GROUP = "📱 GooglePlay服务"
GOOGLE_DOWNLOAD_GROUP = "📦 GooglePlay下载"
GITHUB_GROUP = "🐙 GitHub"
GITHUB_DOWNLOAD_GROUP = "📦 GitHub下载"
DOCKER_GROUP = "🐳 Docker服务"
DOCKER_DOMAINS = ("docker.com", "docker.io", "dockerusercontent.com")
STATIC_GROUP = "🖼️ 静态资源"
STATIC_DOMAINS = ("cloudfront.net",)

# Match the unlimited-traffic label together with the region, regardless of
# whether the flag/country name appears before or after the label in the node name.
# SubConverter turns these into url-test groups, which periodically select the
# lowest-latency matching node. The supported regions match the supplied examples.
UNLIMITED_GROUPS = [
    ("🌏 无限流量-日本", "不限流量.*(日本|JP|Japan|🇯🇵)|(日本|JP|Japan|🇯🇵).*不限流量"),
    ("🌏 无限流量-法国", "不限流量.*(法国|FR|France|🇫🇷)|(法国|FR|France|🇫🇷).*不限流量"),
    ("🌏 无限流量-美国", "不限流量.*(美国|US|USA|United States|🇺🇸)|(美国|US|USA|United States|🇺🇸).*不限流量"),
]
UNLIMITED_GROUP_NAMES = [name for name, _ in UNLIMITED_GROUPS]
URL_TEST_URL = "https://www.gstatic.com/generate_204"


REGION_GROUPS = {
    "🇭🇰 香港节点": "🇭🇰",
    "🇯🇵 日本节点": "🇯🇵",
    "🇺🇲 美国节点": "🇺🇸|🇺🇲",
    "🇸🇬 狮城节点": "🇸🇬",
    "🇨🇳 台湾节点": "🇹🇼",
    "🇰🇷 韩国节点": "🇰🇷",
}
EXTRA_REGIONS = {
    "🇩🇪 德国节点": "🇩🇪|德国|Germany|DE",
    "🇮🇹 意大利节点": "🇮🇹|意大利|Italy|IT",
    "🇬🇧 英国节点": "🇬🇧|英国|United Kingdom|UK|GB",
    "🇫🇷 法国节点": "🇫🇷|法国|France|FR",
    "🇺🇦 乌克兰节点": "🇺🇦|乌克兰|Ukraine|UA",
    "🇨🇦 加拿大节点": "🇨🇦|加拿大|Canada|CA",
    "🇹🇭 泰国节点": "🇹🇭|泰国|Thailand|TH",
    "🇹🇷 土耳其节点": "🇹🇷|土耳其|Turkey|Türkiye|TR",
    "🇻🇳 越南节点": "🇻🇳|越南|Vietnam|VN",
    "🇲🇾 马来西亚节点": "🇲🇾|马来西亚|大马|Malaysia|MY",
    "🇦🇺 澳大利亚节点": "🇦🇺|澳大利亚|澳洲|Australia|AU",
    "🇮🇩 印度尼西亚节点": "🇮🇩|印度尼西亚|印尼|Indonesia|ID",
    "🇵🇭 菲律宾节点": "🇵🇭|菲律宾|Philippines|PH",
    "🇮🇳 印度节点": "🇮🇳|印度(?!尼西亚)|India|IN",
    "🇷🇺 俄罗斯节点": "🇷🇺|俄罗斯|俄国|Russia|RU",
}
MORE_REGIONS_GROUP = "🌏 更多地区"
MANUAL_GROUPS = ("🚀 手动切换1", "🚀 手动切换2", "🚀 手动切换3", "🔗 住宅中转专用")
RESIDENTIAL_GROUP = "🏠 住宅节点"
RESIDENTIAL_SLOTS = (1, 2, 3)
RESIDENTIAL_GROUPS = (RESIDENTIAL_GROUP, *(f"{RESIDENTIAL_GROUP}{slot}" for slot in RESIDENTIAL_SLOTS))
RESIDENTIAL_DIALERS = tuple(f"🔗 住宅中转专用{slot}" for slot in RESIDENTIAL_SLOTS)
HIGH_RATE_GROUP = "⚡ 高倍率地区"
LOW_RATE_GROUP = "🍃 低倍率节点"


def rate_pattern(number):
    """Match a labeled decimal rate without matching part of a larger number."""
    return (
        rf"(?:^|[^0-9.])(?:{number})\s*(?:倍|[x×](?![a-z0-9]))"
        rf"|(?:^|[^a-z0-9.])(?:倍率\s*[:：=]?\s*|[x×]\s*)(?:{number})(?![a-z0-9.])"
    )


HIGH_RATE = rate_pattern(r"[2-9][0-9]*(?:\.[0-9]+)?|1[0-9]+(?:\.[0-9]+)?|1\.0*[1-9][0-9]*")
LOW_RATE = rate_pattern(r"0\.0*[1-9][0-9]*")


EXCLUDE_HIGH_RATE = rf"(?i)^(?!.*(?:{HIGH_RATE}))"


def region_pattern(aliases):
    # A short country code can be followed by a node number, but not by letters.
    aliases = re.sub(
        r"(?:^|(?<=[(|]))[a-zA-Z]{2,3}(?=[|)]|$)",
        lambda match: rf"(?<![a-z]){match[0]}(?![a-z])",
        aliases,
    )
    return f"(?:{aliases})"


def add_rate_groups(content):
    lines = content.splitlines()
    regions = {}
    for index, line in enumerate(lines):
        if not line.startswith("custom_proxy_group="):
            continue
        group, kind, *members = line.removeprefix("custom_proxy_group=").split("`")
        if group == "🚀 节点选择":
            lines[index] += f"`[]{LOW_RATE_GROUP}`[]{HIGH_RATE_GROUP}`[]{MORE_REGIONS_GROUP}"
        elif group == "🚀 手动切换" or group in MANUAL_GROUPS or group in UNLIMITED_GROUP_NAMES:
            pattern, *options = members
            lines[index] = "`".join((
                f"custom_proxy_group={group}", kind, f"{EXCLUDE_HIGH_RATE}.*(?:{pattern})", *options
            ))
        elif group in REGION_GROUPS and kind == "select":
            pattern = next(member for member in members if not member.startswith("[]"))
            region = region_pattern(f"{pattern}|{REGION_GROUPS[group]}")
            regions[group] = region
            lines[index] = f"custom_proxy_group={group}`select`{EXCLUDE_HIGH_RATE}.*{region}"

    extra_regions = {name: region_pattern(aliases) for name, aliases in EXTRA_REGIONS.items()}
    regions.update(extra_regions)
    definitions = [
        f"custom_proxy_group={name}`select`{EXCLUDE_HIGH_RATE}.*{region}"
        for name, region in extra_regions.items()
    ]
    other_group = "🌐 其他地区-高倍率"
    definitions.extend(
        f"custom_proxy_group={name}-高倍率`select`(?i)^(?=.*{region}).*(?:{HIGH_RATE})"
        for name, region in regions.items()
    )
    classified = "|".join(regions.values())
    high_references = "".join(f"`[]{name}-高倍率" for name in regions)
    daily_references = "".join(f"`[]{name}" for name in extra_regions)
    definitions.extend((
        f"custom_proxy_group={other_group}`select`(?i)^(?!.*(?:{classified})).*(?:{HIGH_RATE})",
        f"custom_proxy_group={LOW_RATE_GROUP}`select`(?i){LOW_RATE}",
        f"custom_proxy_group={HIGH_RATE_GROUP}`select{high_references}`[]{other_group}",
        f"custom_proxy_group={MORE_REGIONS_GROUP}`select{daily_references}",
    ))
    last_group = max(i for i, line in enumerate(lines) if line.startswith("custom_proxy_group="))
    lines[last_group + 1:last_group + 1] = definitions
    return "\n".join(lines) + "\n"


def add_empty_group_fallbacks(content):
    """Prevent SubConverter from inserting DIRECT into groups with no matching nodes."""
    lines = content.splitlines()
    for index, line in enumerate(lines):
        if not line.startswith("custom_proxy_group="):
            continue
        group, kind, *members = line.split("`")
        if kind == "select":
            options = []
        elif kind == "url-test":
            # The test URL and interval must stay after the group members.
            members, options = members[:-2], members[-2:]
        else:
            continue
        if not any(member.startswith("[]") for member in members):
            lines[index] = "`".join((group, kind, *members, "[]REJECT", *options))
    return "\n".join(lines) + "\n"


def add_clash_rule_base(content):
    base_file = ROOT / "mihomo" / "GeneralClashConfig.yml"

    # 没有自定义基础模板就不启用
    if not base_file.is_file():
        return content

    url = (
        f"https://raw.githubusercontent.com/"
        f"{REPOSITORY}/{CLASH_BASE_REF}/mihomo/GeneralClashConfig.yml"
    )

    setting = f"clash_rule_base={url}"

    lines = content.splitlines()

    # 删除已有的 clash_rule_base（包括注释行）
    lines = [
        line for line in lines
        if not re.match(r"^\s*;?\s*clash_rule_base\s*=", line)
    ]

    # 添加到 [custom] 配置段内
    index = next(
        (
            i for i, line in enumerate(lines)
            if line.strip() == "[custom]"
        ),
        None
    )

    if index is None:
        raise ValueError("找不到 [custom] 配置段")

    lines.insert(index + 1, setting)

    return "\n".join(lines) + "\n"


def add_service_groups(content):
    upstream_google_cn = f"ruleset=🎯 全球直连,{ACL4SSR_CLASH}/GoogleCN.list"
    upstream_proxy = f"ruleset=🚀 节点选择,{ACL4SSR_CLASH}/ProxyGFWlist.list"
    if content.count(upstream_google_cn) != 1 or content.count(upstream_proxy) != 1:
        raise ValueError("Upstream GoogleCN or ProxyGFWlist insertion point changed")

    # Specific Google rules must precede GoogleCN and the broad Google list.
    content = content.replace(upstream_google_cn, "\n".join((
        f"ruleset={GOOGLE_DOWNLOAD_GROUP},[]DOMAIN-SUFFIX,xn--ngstr-lra8j.com",
        f"ruleset={GOOGLE_PLAY_GROUP},[]DOMAIN-SUFFIX,services.googleapis.cn",
        f"ruleset={GOOGLE_PLAY_GROUP},{ACL4SSR_CLASH}/Ruleset/GoogleCNProxyIP.list",
        f"ruleset={GOOGLE_CN_GROUP},{ACL4SSR_CLASH}/GoogleCN.list",
    )))

    # Separate only hosts dedicated to GitHub distribution. Shared hosts such
    # as github.com and githubusercontent.com also carry ordinary traffic.
    github_downloads = ("codeload.github.com", "release-assets.githubusercontent.com",
                        "objects.githubusercontent.com", "pkg-containers.githubusercontent.com")
    github_domains = ("github.com", "githubusercontent.com", "githubassets.com", "github.io", "github.dev")
    service_rules = [
        f"ruleset={DOCKER_GROUP},[]DOMAIN-SUFFIX,{domain}"
        for domain in DOCKER_DOMAINS
    ]
    service_rules.extend(
        f"ruleset={DOCKER_GROUP},[]DOMAIN-SUFFIX,{domain}"
        for domain in ("ghcr.io",)
    )
    service_rules.extend(
        f"ruleset={group},[]DOMAIN-SUFFIX,{domain}"
        for group, domains in ((GITHUB_DOWNLOAD_GROUP, github_downloads), (GITHUB_GROUP, github_domains))
        for domain in domains
    )
    service_rules.append(f"ruleset={GOOGLE_GROUP},{ACL4SSR_CLASH}/Ruleset/Google.list")
    service_rules.extend(f"ruleset={STATIC_GROUP},[]DOMAIN-SUFFIX,{domain}" for domain in STATIC_DOMAINS)
    content = content.replace(upstream_proxy, "\n".join((*service_rules, upstream_proxy)))

    groups = []
    for group, defaults in (
        (GOOGLE_GROUP, ("🚀 节点选择", "DIRECT")),
        (GOOGLE_CN_GROUP, ("DIRECT", "🚀 节点选择")),
        (GOOGLE_PLAY_GROUP, ("🚀 节点选择", "DIRECT")),
        (GOOGLE_DOWNLOAD_GROUP, ("🚀 节点选择", "DIRECT")),
        (GITHUB_GROUP, ("🚀 节点选择", "DIRECT")),
        (GITHUB_DOWNLOAD_GROUP, (GITHUB_GROUP, "DIRECT", "🚀 节点选择")),
        (DOCKER_GROUP, ("🚀 节点选择", "DIRECT")),
        (STATIC_GROUP, ("🚀 节点选择", "DIRECT")),
    ):
        choices = (*defaults, *REGION_GROUPS, "🚀 手动切换")
        groups.append(f"custom_proxy_group={group}`select" + "".join(f"`[]{name}" for name in choices))
    index = content.index("\n", content.rindex("\ncustom_proxy_group=") + 1) + 1
    return content[:index] + "\n".join(groups) + "\n" + content[index:]


def add_manual_groups(content):
    node_only_groups = (*MANUAL_GROUPS, "🚀 手动切换", "🎥 奈飞节点")
    lines = content.splitlines()
    result = []

    for line in lines:
        if line.startswith("custom_proxy_group="):
            name = line.split("=", 1)[1].split("`", 1)[0]

            # 手动切换和奈飞节点只收录实际节点；业务组可以引用这些组。
            if name not in node_only_groups and "`select`" in line:
                for group in (*MANUAL_GROUPS, *UNLIMITED_GROUP_NAMES, *RESIDENTIAL_GROUPS):
                    reference = f"`[]{group}"
                    if reference not in line:
                        line += reference

        result.append(line)

    # 在现有策略组末尾添加手动切换组和按地区自动测速的无限流量组。
    definitions = [
        f"custom_proxy_group={group}`select`.*"
        for group in MANUAL_GROUPS
    ]
    definitions.extend(
        f"custom_proxy_group={name}`url-test`{pattern}`{URL_TEST_URL}`300,,50"
        for name, pattern in UNLIMITED_GROUPS
    )

    ai_static_choices = (
        "DIRECT", "🚀 节点选择", "🚀 手动切换",
        *MANUAL_GROUPS, *UNLIMITED_GROUP_NAMES, *RESIDENTIAL_GROUPS,
    )
    ai_static_definition = (
        f"custom_proxy_group={AI_STATIC_GROUP}`select"
        + "".join(f"`[]{name}" for name in ai_static_choices)
    )

    # 插入在最后一个 custom_proxy_group 之后；AI 静态资源组默认直连。
    last_index = max(
        i for i, line in enumerate(result)
        if line.startswith("custom_proxy_group=")
    )

    bt_nodes = r"custom_proxy_group=📥 BT专用节点`select`(?i)bt\s*下载"
    bt_choices = (
        "📥 BT专用节点", *UNLIMITED_GROUP_NAMES, "🚀 手动切换", "🚀 节点选择", *RESIDENTIAL_GROUPS,
    )
    bt_policy = "custom_proxy_group=📥 BT下载`select" + "".join(f"`[]{name}" for name in bt_choices)
    residential = [f"custom_proxy_group={RESIDENTIAL_GROUP}`select`住宅"]
    residential.extend(
        rf"custom_proxy_group={RESIDENTIAL_GROUP}{slot}`select`住宅(?:节点)?[ _-]*{slot}(?![0-9.]|\s*(?:倍|[x×]))"
        for slot in RESIDENTIAL_SLOTS
    )
    residential.extend(
        f"custom_proxy_group={name}`select`{EXCLUDE_HIGH_RATE}(?!.*住宅).*"
        for name in RESIDENTIAL_DIALERS
    )
    for definition in reversed(definitions + [ai_static_definition, bt_nodes, bt_policy, *residential]):
        if not any(line == definition for line in result):
            result.insert(last_index + 1, definition)

    return "\n".join(result) + "\n"


def normalize_list_filenames():
    """Rename local .list files to Or + UpperCamelCase; fail on collisions."""
    for folder in LIST_GROUPS:
        directory = ROOT / "rulesets" / folder
        if not directory.is_dir():
            continue
        for file in sorted(directory.rglob("*.list")):
            if file.is_symlink() or not file.is_file():
                continue
            # Only add prefix when absent. Capitalize first char to match UpperCamelCase.
            stem = file.stem
            renamed = stem if stem.startswith("Or") else "Or" + stem[:1].upper() + stem[1:]
            target = file.with_name(renamed + ".list")
            if target != file:
                if target.exists():
                    raise FileExistsError(f"Ruleset filename collision: {file} -> {target}")
                file.rename(target)
                print(f"Renamed {file.relative_to(ROOT)} -> {target.relative_to(ROOT)}")


def rulesets():
    entries = []
    for folder, group in GROUPS.items():
        directory = ROOT / "rules" / folder
        if not directory.exists():
            continue
        for file in sorted(directory.rglob("*.yaml")) + sorted(directory.rglob("*.yml")):
            if file.is_symlink() or not file.is_file():
                continue
            content = file.read_text(encoding="utf-8")
            if not re.search(r"(?m)^payload:\s*$", content):
                raise ValueError(f"Invalid rule-provider payload: {file}")
            if not re.search(r"(?m)^\s+-\s+\S", content):
                raise ValueError(f"Rule-provider is empty: {file}")
            relative = file.relative_to(ROOT).as_posix()
            url = f"https://raw.githubusercontent.com/{REPOSITORY}/{REF}/{relative}"
            entries.append(f"ruleset={group},clash-classic:{url},{INTERVAL}")

    for folder, group in LIST_GROUPS.items():
        directory = ROOT / "rulesets" / folder
        if not directory.is_dir():
            continue
        for file in sorted(directory.rglob("*.list")):
            if file.is_symlink() or not file.is_file():
                continue
            if not any(
                line.strip() and not line.lstrip().startswith("#")
                for line in file.read_text(encoding="utf-8").splitlines()
            ):
                raise ValueError(f"Empty .list ruleset: {file}")
            relative = file.relative_to(ROOT).as_posix()
            url = f"https://raw.githubusercontent.com/{REPOSITORY}/{REF}/{relative}"

            # AI static assets use their own selectable policy group.
            if relative == "rulesets/DIRECT/OrAiStatic.list":
                entries.insert(0, f"ruleset={AI_STATIC_GROUP},{url}")
            elif relative == "rulesets/DIRECT/OrCustom.list" and (ROOT / "mihomo" / "GeneralClashConfig.yml").is_file():
                entries.append(f"ruleset={group},[]RULE-SET,OrCustom")
            else:
                entries.append(f"ruleset={group},{url}")

    if not entries:
        raise ValueError("No rulesets under rules/ or rulesets/")
    # Local clients can identify RustDesk. A router cannot see LAN client
    # processes, so keep normal domain routing and its process mode intact.
    return ["ruleset=DIRECT,[]PROCESS-NAME,RustDesk",
            "ruleset=DIRECT,[]PROCESS-NAME,rustdesk", *entries]


def merge(upstream):
    lines = upstream.lstrip("\ufeff").splitlines()
    custom_start = next((i for i, line in enumerate(lines) if line.strip() == "[custom]"), None)
    if custom_start is None:
        raise ValueError("Upstream lacks [custom] section")
    custom_end = next((i for i in range(custom_start + 1, len(lines))
                       if re.fullmatch(r"\s*\[[^\]]+\]\s*(?:;.*)?", lines[i])), len(lines))
    first = next((i for i in range(custom_start + 1, custom_end)
                  if lines[i].lstrip().startswith("ruleset=")), None)
    if first is None:
        raise ValueError("Upstream [custom] section lacks ruleset= entries")
    custom = ["; >>> LOCAL REMOTE RULE PROVIDERS >>>", *rulesets(), "; <<< LOCAL REMOTE RULE PROVIDERS <<<", ""]
    lines[first:first] = custom
    return "\n".join(lines) + "\n"


def main():
    normalize_list_filenames()
    with urlopen(SOURCE, timeout=40) as response:
        upstream = response.read().decode("utf-8-sig")
    entries = rulesets()
    # 合并自定义远程规则集
    generated = merge(upstream)
    # 新增手动切换、无限流量地区测速和 AI 静态资源策略组
    generated = add_manual_groups(add_service_groups(generated))
    generated = add_rate_groups(generated)
    generated = add_empty_group_fallbacks(generated)
    # 自动检测并启用自定义 Mihomo 基础配置
    generated = add_clash_rule_base(generated)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != generated:
        OUTPUT.write_text(generated, encoding="utf-8")
        print(f"Updated {OUTPUT.relative_to(ROOT)} with {len(entries)} remote rulesets")
    else:
        print("No changes")


if __name__ == "__main__":
    main()
