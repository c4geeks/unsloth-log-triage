import json, random

SYSTEM = ("You triage Linux log lines. Reply with one JSON object and nothing else: "
          '{"service": "<program that logged the line>", "category": "<category>", "severity": "<severity>"}. '
          "category is one of: disk, memory, network, auth, service, tls, database, kernel. "
          "severity is one of: info, warning, critical.")

HOSTS = ["web01", "web02", "db01", "db02", "app01", "app02", "k8s-node1", "k8s-node2",
         "lb01", "ci-runner", "mail01", "cache01", "vault01", "mon01", "edge01", "files01"]
USERS = ["deploy", "ubuntu", "admin", "jenkins", "backup", "root", "git", "postgres", "ansible", "oracle"]
IPS = ["10.0.1.%d" % i for i in range(20, 90)] + ["192.168.10.%d" % i for i in range(2, 60)]
MOUNTS = ["/", "/var", "/var/lib/docker", "/home", "/srv", "/var/log", "/data", "/boot"]
UNITS = ["nginx.service", "php-fpm.service", "redis.service", "grafana-server.service",
         "prometheus.service", "gitlab-runner.service", "postfix.service", "containerd.service"]
DBS = ["orders", "billing", "inventory", "auth", "metrics", "wordpress"]
DOMAINS = ["shop.example.com", "api.example.com", "git.example.com", "grafana.example.com", "mail.example.com"]
IFACES = ["eth0", "ens18", "ens3", "enp1s0", "bond0"]


def pick(rng, xs):
    return rng.choice(xs)


def pct_sev(p):
    return "critical" if p >= 95 else ("warning" if p >= 85 else "info")


# Each template returns (line, service, category, severity). Severity follows house rules:
# disk/memory by threshold, failures that stop service are critical, retries and slowness are warnings.
def t_df(rng):
    p = rng.randint(70, 99); m = pick(rng, MOUNTS)
    return f"node_exporter[{rng.randint(800,9000)}]: filesystem {m} usage at {p}% on {pick(rng, HOSTS)}", "node_exporter", "disk", pct_sev(p)

def t_ext4(rng):
    return f"kernel: EXT4-fs error (device sda{rng.randint(1,4)}): ext4_find_entry:1455: inode #{rng.randint(1000,99999)}: comm {pick(rng, ['rsync','tar','java','python3'])}: reading directory lblock 0", "kernel", "disk", "critical"

def t_smart(rng):
    n = rng.randint(1, 40)
    return f"smartd[{rng.randint(500,3000)}]: Device: /dev/sd{pick(rng,'abcd')} [SAT], {n} Currently unreadable (pending) sectors", "smartd", "disk", "warning"

def t_lvm(rng):
    p = rng.randint(70, 99)
    return f"lvm[{rng.randint(300,2000)}]: Thin pool vg0-thinpool-tpool data is now {p}.{rng.randint(0,99):02d}% full.", "lvm", "disk", pct_sev(p)

def t_fstrim(rng):
    return f"fstrim[{rng.randint(1000,9000)}]: {pick(rng, MOUNTS)}: {rng.randint(1,90)}.{rng.randint(0,9)} GiB ({rng.randint(10**9, 9*10**10)} bytes) trimmed on /dev/mapper/vg0-root", "fstrim", "disk", "info"

def t_xfs(rng):
    return f"kernel: XFS (dm-{rng.randint(0,5)}): Metadata I/O error in \"xfs_trans_read_buf_map\" at daddr 0x{rng.randint(4096, 10**7):x} len 8 error 5", "kernel", "disk", "critical"

def t_oom(rng):
    proc = pick(rng, ["java", "node", "postgres", "python3", "mysqld", "elasticsearch"])
    return f"kernel: Out of memory: Killed process {rng.randint(1000,90000)} ({proc}) total-vm:{rng.randint(10**6, 9*10**6)}kB, anon-rss:{rng.randint(10**5, 8*10**6)}kB", "kernel", "memory", "critical"

def t_memexp(rng):
    p = rng.randint(70, 99)
    return f"node_exporter[{rng.randint(800,9000)}]: memory usage at {p}% on {pick(rng, HOSTS)}", "node_exporter", "memory", pct_sev(p)

def t_earlyoom(rng):
    return f"earlyoom[{rng.randint(300,3000)}]: mem avail: {rng.randint(100,900)} of {rng.randint(7000,64000)} MiB ({rng.randint(1,9)}.{rng.randint(0,99):02d}%), swap free: 0 of 0 MiB (0.00%)", "earlyoom", "memory", "warning"

def t_systemd_oomd(rng):
    u = pick(rng, UNITS)
    return f"systemd-oomd[{rng.randint(300,3000)}]: Killed /system.slice/{u} due to memory pressure for /system.slice being {rng.randint(60,99)}.{rng.randint(0,99):02d}% > 50.00% for > 20s with reclaim activity", "systemd-oomd", "memory", "critical"

def t_swap(rng):
    return f"kernel: Adding {rng.choice([2097148, 4194300, 8388604])}k swap on /swapfile.  Priority:-2 extents:{rng.randint(1,12)} across:{rng.randint(2,9)}000000k SS", "kernel", "memory", "info"

def t_hugepages(rng):
    return f"kernel: HugeTLB: allocation of {rng.randint(1,64)} hugepages of size 2048 KiB failed on node {rng.randint(0,1)}", "kernel", "memory", "warning"

def t_link_down(rng):
    return f"kernel: {pick(rng, IFACES)}: Link is Down", "kernel", "network", "critical"

def t_link_up(rng):
    return f"kernel: {pick(rng, IFACES)}: Link is Up - {pick(rng, ['1Gbps','10Gbps','25Gbps'])}/Full - flow control rx/tx", "kernel", "network", "info"

def t_dns(rng):
    return f"systemd-resolved[{rng.randint(300,3000)}]: Using degraded feature set UDP instead of EDNS0 for DNS server {pick(rng, IPS)}.", "systemd-resolved", "network", "warning"

def t_conntrack(rng):
    return f"kernel: nf_conntrack: nf_conntrack: table full, dropping packet", "kernel", "network", "critical"

def t_nm(rng):
    return f"NetworkManager[{rng.randint(500,3000)}]: <info>  [{rng.randint(1700000000,1800000000)}.{rng.randint(1000,9999)}] dhcp4 ({pick(rng, IFACES)}): state changed new lease, address={pick(rng, IPS)}", "NetworkManager", "network", "info"

def t_bond(rng):
    return f"kernel: bond0: (slave {pick(rng, ['ens1f0','ens1f1','eno1','eno2'])}): link status definitely down, disabling slave", "kernel", "network", "warning"

def t_ssh_fail(rng):
    return f"sshd[{rng.randint(1000,90000)}]: Failed password for invalid user {pick(rng, ['test','oracle','admin','pi','ftpuser','guest'])} from {pick(rng, IPS)} port {rng.randint(30000,65000)} ssh2", "sshd", "auth", "warning"

def t_ssh_ok(rng):
    return f"sshd[{rng.randint(1000,90000)}]: Accepted publickey for {pick(rng, USERS)} from {pick(rng, IPS)} port {rng.randint(30000,65000)} ssh2: ED25519 SHA256:{''.join(rng.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijk0123456789') for _ in range(12))}", "sshd", "auth", "info"

def t_sudo(rng):
    return f"sudo[{rng.randint(1000,90000)}]: {pick(rng, USERS)} : user NOT in sudoers ; TTY=pts/{rng.randint(0,5)} ; PWD=/home/{pick(rng, USERS)} ; USER=root ; COMMAND=/usr/bin/{pick(rng, ['systemctl','apt','dnf','vim','cat'])}", "sudo", "auth", "warning"

def t_f2b(rng):
    return f"fail2ban.actions[{rng.randint(500,3000)}]: NOTICE  [sshd] Ban {pick(rng, IPS)}", "fail2ban", "auth", "info"

def t_pam_lock(rng):
    return f"pam_faillock(sshd:auth): Consecutive login failures for user {pick(rng, USERS)} account temporarily locked", "sshd", "auth", "warning"

def t_sssd(rng):
    return f"sssd_be[{rng.randint(500,3000)}]: Backend is offline, LDAP server ldap.example.com unreachable", "sssd_be", "auth", "critical"

def t_unit_fail(rng):
    u = pick(rng, UNITS)
    return f"systemd[1]: {u}: Main process exited, code=exited, status={rng.randint(1,3)}/FAILURE", "systemd", "service", "critical"

def t_unit_start(rng):
    u = pick(rng, UNITS)
    return f"systemd[1]: Started {u} - {u.split('.')[0].title()} Server.", "systemd", "service", "info"

def t_restart(rng):
    u = pick(rng, UNITS)
    return f"systemd[1]: {u}: Scheduled restart job, restart counter is at {rng.randint(2,9)}.", "systemd", "service", "warning"

def t_nginx_up(rng):
    return f"nginx[{rng.randint(1000,90000)}]: {rng.randint(2025,2026)}/0{rng.randint(1,9)}/1{rng.randint(0,9)} 0{rng.randint(0,9)}:{rng.randint(10,59)}:{rng.randint(10,59)} [error] {rng.randint(100,9999)}#0: *{rng.randint(1,99999)} upstream timed out (110: Connection timed out) while reading response header from upstream, upstream: \"http://{pick(rng, IPS)}:{pick(rng, ['8080','9000','3000'])}/\"", "nginx", "service", "warning"

def t_php(rng):
    return f"php-fpm[{rng.randint(1000,90000)}]: [WARNING] [pool www] server reached pm.max_children setting ({pick(rng, ['5','10','20','50'])}), consider raising it", "php-fpm", "service", "warning"

def t_cron(rng):
    return f"CRON[{rng.randint(1000,90000)}]: ({pick(rng, USERS)}) CMD (/usr/local/bin/{pick(rng, ['backup.sh','rotate.sh','sync-assets.sh','report.py'])})", "CRON", "service", "info"

def t_cert_exp(rng):
    d = rng.randint(1, 30)
    return f"certbot[{rng.randint(1000,90000)}]: Certificate for {pick(rng, DOMAINS)} expires in {d} days", "certbot", "tls", "critical" if d <= 7 else "warning"

def t_cert_renew(rng):
    return f"certbot[{rng.randint(1000,90000)}]: Congratulations, all renewals succeeded: /etc/letsencrypt/live/{pick(rng, DOMAINS)}/fullchain.pem (success)", "certbot", "tls", "info"

def t_hs_fail(rng):
    return f"nginx[{rng.randint(1000,90000)}]: [crit] {rng.randint(100,9999)}#0: *{rng.randint(1,99999)} SSL_do_handshake() failed (SSL: error:0A00010B:SSL routines::wrong version number) while SSL handshaking, client: {pick(rng, IPS)}", "nginx", "tls", "warning"

def t_cert_expired(rng):
    return f"postfix/smtp[{rng.randint(1000,90000)}]: certificate verification failed for {pick(rng, ['mx1','mx2','relay'])}.example.net[{pick(rng, IPS)}]:25: certificate has expired", "postfix/smtp", "tls", "critical"

def t_haproxy_tls(rng):
    return f"haproxy[{rng.randint(1000,90000)}]: {pick(rng, IPS)}:{rng.randint(30000,65000)} [{rng.randint(10,28)}/Nov/2026:0{rng.randint(0,9)}:{rng.randint(10,59)}:{rng.randint(10,59)}.{rng.randint(100,999)}] fe_https/1: SSL handshake failure", "haproxy", "tls", "warning"

def t_acme_ok(rng):
    return f"lego[{rng.randint(1000,90000)}]: [INFO] [{pick(rng, DOMAINS)}] acme: Validations succeeded; requesting certificates", "lego", "tls", "info"

def t_pg_conn(rng):
    return f"postgres[{rng.randint(1000,90000)}]: FATAL:  sorry, too many clients already", "postgres", "database", "critical"

def t_pg_slow(rng):
    return f"postgres[{rng.randint(1000,90000)}]: LOG:  duration: {rng.randint(2000,90000)}.{rng.randint(100,999)} ms  statement: SELECT * FROM {pick(rng, DBS)}_events WHERE created_at > now() - interval '7 days'", "postgres", "database", "warning"

def t_pg_ckpt(rng):
    return f"postgres[{rng.randint(1000,90000)}]: LOG:  checkpoint complete: wrote {rng.randint(100,9000)} buffers ({rng.randint(1,30)}.{rng.randint(0,9)}%); 0 WAL file(s) added, {rng.randint(0,5)} removed, {rng.randint(0,5)} recycled", "postgres", "database", "info"

def t_mysql_dead(rng):
    return f"mysqld[{rng.randint(1000,90000)}]: [ERROR] [MY-012574] [InnoDB] Unable to lock ./ibdata1 error: 11", "mysqld", "database", "critical"

def t_redis_bg(rng):
    return f"redis-server[{rng.randint(1000,90000)}]: Background saving started by pid {rng.randint(1000,90000)}", "redis-server", "database", "info"

def t_mongo(rng):
    return f"mongod[{rng.randint(1000,90000)}]: Slow query: {{\"ns\": \"{pick(rng, DBS)}.events\", \"durationMillis\": {rng.randint(1000,60000)}, \"planSummary\": \"COLLSCAN\"}}", "mongod", "database", "warning"

def t_hung(rng):
    return f"kernel: INFO: task {pick(rng, ['jbd2/sda1-8','kworker/u16:2','postgres','java'])}:{rng.randint(100,90000)} blocked for more than {pick(rng, ['120','240','360'])} seconds.", "kernel", "kernel", "warning"

def t_soft_lockup(rng):
    return f"kernel: watchdog: BUG: soft lockup - CPU#{rng.randint(0,63)} stuck for {rng.randint(22,90)}s! [{pick(rng, ['qemu-kvm','java','ksoftirqd/3','kworker/2:1'])}:{rng.randint(100,90000)}]", "kernel", "kernel", "critical"

def t_mce(rng):
    return f"kernel: mce: [Hardware Error]: Machine check events logged", "kernel", "kernel", "critical"

def t_microcode(rng):
    return f"kernel: microcode: Microcode Update Driver: v2.2.", "kernel", "kernel", "info"

def t_segfault(rng):
    proc = pick(rng, ["node", "python3", "php-fpm", "convert", "ffmpeg"])
    return f"kernel: {proc}[{rng.randint(1000,90000)}]: segfault at {rng.randint(0, 2**32):x} ip {rng.randint(2**40, 2**44):016x} sp {rng.randint(2**40, 2**44):016x} error 4 in libc.so.6", "kernel", "kernel", "warning"

def t_taint(rng):
    return f"kernel: {pick(rng, ['nvidia','zfs','vboxdrv'])}: module verification failed: signature and/or required key missing - tainting kernel", "kernel", "kernel", "info"

TEMPLATES = {
    "disk": [t_df, t_ext4, t_smart, t_lvm, t_fstrim, t_xfs],
    "memory": [t_oom, t_memexp, t_earlyoom, t_systemd_oomd, t_swap, t_hugepages],
    "network": [t_link_down, t_link_up, t_dns, t_conntrack, t_nm, t_bond],
    "auth": [t_ssh_fail, t_ssh_ok, t_sudo, t_f2b, t_pam_lock, t_sssd],
    "service": [t_unit_fail, t_unit_start, t_restart, t_nginx_up, t_php, t_cron],
    "tls": [t_cert_exp, t_cert_renew, t_hs_fail, t_cert_expired, t_haproxy_tls, t_acme_ok],
    "database": [t_pg_conn, t_pg_slow, t_pg_ckpt, t_mysql_dead, t_redis_bg, t_mongo],
    "kernel": [t_hung, t_soft_lockup, t_mce, t_microcode, t_segfault, t_taint],
}


def row(fn, rng, split):
    line, service, category, severity = fn(rng)
    answer = json.dumps({"service": service, "category": category, "severity": severity})
    return {"split": split, "template": fn.__name__,
            "conversations": [{"role": "system", "content": SYSTEM},
                              {"role": "user", "content": line},
                              {"role": "assistant", "content": answer}]}


def main():
    rng = random.Random(3407)
    seen, unseen = [], []
    for cat, fns in TEMPLATES.items():
        # the last template of each category never appears in training
        seen += fns[:-1]
        unseen.append(fns[-1])
    train = [row(rng.choice(seen), rng, "train") for _ in range(800)]
    train_lines = {r["conversations"][1]["content"] for r in train}
    test = []
    while len(test) < 120:
        r = row(rng.choice(seen), rng, "test-seen")
        # a test line that also appears in training would score memory, not skill
        if r["conversations"][1]["content"] not in train_lines:
            test.append(r)
    test += [row(fn, rng, "test-unseen") for fn in unseen for _ in range(10)]
    for name, rows in (("train.jsonl", train), ("test.jsonl", test)):
        with open(name, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    print(f"train rows: {len(train)}  test rows: {len(test)} "
          f"(seen templates: {sum(r['split']=='test-seen' for r in test)}, "
          f"unseen templates: {sum(r['split']=='test-unseen' for r in test)})")


if __name__ == "__main__":
    main()
