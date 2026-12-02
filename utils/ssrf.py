"""Защита от SSRF: проверка URL на обращение во внутренние адресы.

Вебхуки и подобные исходящие запросы не должны вести на loopback,
private-сети, link-local и адреса облачных метаданных (169.254.169.254):
иначе атакующий заставляет сервер читать внутренние сервисы.

Проверяются ВСЕ адреса, на которые разрешается имя хоста (DNS может
отдавать несколько A/AAAA-записей). Редиректы при отправке запрещены.
"""

import ipaddress
import socket
from urllib.parse import urlparse

# зарезервированные/служебные диапазоны, не входящие в is_private
_EXTRA_BLOCKED = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),   # CGNAT
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("240.0.0.0/4"),     # reserved + broadcast
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("64:ff9b::/96"),    # NAT64
    ipaddress.ip_network("100::/64"),
    ipaddress.ip_network("2001:db8::/32"),
)


def is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """True — адрес внутренний/служебный, обращение к нему запрещено."""
    if ip.version == 6 and isinstance(ip, ipaddress.IPv6Address):
        mapped = ip.ipv4_mapped  # ::ffff:127.0.0.1 и подобные
        if mapped is not None:
            ip = mapped
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return True
    return any(ip in net for net in _EXTRA_BLOCKED if net.version == ip.version)


def safe_url_error(url: str) -> str | None:
    """Возвращает описание проблемы, если URL небезопасен; None — ок.

    Схема обязана быть http/https, хост — разрешаться в публичные адреса.
    """
    try:
        parsed = urlparse(url)
    except ValueError as exc:
        return f"invalid url: {exc}"
    if parsed.scheme not in ("http", "https"):
        return "url scheme must be http or https"
    host = parsed.hostname
    if not host:
        return "url has no host"

    # хост — уже IP?
    try:
        ip = ipaddress.ip_address(host)
        if is_blocked_ip(ip):
            return f"url points to a blocked address ({host})"
        return None
    except ValueError:
        pass

    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except (socket.gaierror, UnicodeError, ValueError) as exc:
        return f"cannot resolve host {host}: {exc}"

    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            return f"unparsable address for host {host}"
        if is_blocked_ip(ip):
            return f"url resolves to a blocked address ({addr})"
    return None


def is_safe_url(url: str) -> bool:
    """True — URL можно безопасно запрашивать с сервера."""
    return safe_url_error(url) is None
