# SPDX-License-Identifier: MIT
"""Runs the real script on a made-up /sys, /etc and /run, and cuts the power after every command."""
import concurrent.futures as cf, os, pathlib, re, subprocess, tempfile, unittest
HERE = pathlib.Path(__file__).parent.parent/'wifi'
SOFT, FULL = 'mt7932-softmac', 'mt7932-fullmac'
STUB = r'''#!/bin/bash
root=@R@; dev=$root/sys/bus/pci/devices/0000:01:00.0; echo "${0##*/} $*" >> $root/log
bind() { ln -sfn ../drivers/$1 $dev/driver; mkdir -p $dev/net/wlan0; }
over() { tr -d '\n' < $dev/driver_override; }
case ${0##*/} in
id) echo 0;; sleep) ;; sync) [ ! -e $root/nosync ];; modinfo) [ ! -e $root/nomodule ];;
systemctl) case $1 in is-system-running) cat $root/state;; is-enabled) [ -e $root/enabled ];; enable) [ ! -e $root/noenable ] && touch $root/enabled;; disable) /bin/rm -f $root/enabled;; esac;;
rm) [ ! -e $root/readonly ] || case "$*" in *next*) exit 1;; esac; /bin/rm "$@";;
modprobe) echo "$1 ticket=$([ -e $root/etc/aurora-wifi-driver.next ] && echo yes || echo no)" >> $root/loads
  [ ! -e $root/broken-$1 ] || exit 1
  [ "$1" != -r ] || exit 0
  if [ -e $root/refuses ]; then rmdir $dev/net/wlan0; exit 0; fi
  if [ "$*" = "mt7932-softmac take=1" ]; then /bin/rm $dev/driver; echo $1 > $dev/driver_override; [ -e $root/no-probe ] || bind $1; [ -e $root/late-fail ] || : > $dev/softmac_sta; exit 0; fi
  [ -e $dev/driver ] || [ -n "$(over)" ] || bind $1; exit 0;;
esac
'''
class Mac:
    def __init__(s):
        s.t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); s.r = pathlib.Path(s.t.name); r = s.r
        s.dev = r/'sys/bus/pci/devices/0000:01:00.0'; s.dev.mkdir(parents=True); (r/'etc').mkdir(); (r/'run').mkdir(); (r/'bin').mkdir()
        (s.dev/'vendor').write_text('0x14c3\n'); (s.dev/'device').write_text('0x7932\n'); (s.dev/'driver_override').write_text('\n')
        other = r/'sys/bus/pci/devices/0000:01:00.1'; other.mkdir(); (other/'vendor').write_text('0x14c3\n'); (other/'device').write_text('0x793b\n')
        (r/'sys/bus/pci/drivers_probe').write_text(''); (r/'state').write_text('running\n')
        for n in 'id sleep sync modinfo systemctl rm modprobe'.split():
            p = r/'bin'/n; p.write_text(STUB.replace('@R@', str(r))); p.chmod(0o755)
        t = (HERE/'aurora-wifi-driver').read_text()
        t = t.replace('PATH=/usr/sbin', f'PATH={r}/bin:/usr/sbin')
        for d in ('/etc/aurora', '/run/aurora', '/sys/bus'): t = t.replace('='+d, f'={r}{d}')
        s.sh = r/'tool'; s.sh.write_text(t)
    next = property(lambda s: s.r/'etc/aurora-wifi-driver.next')
    def run(s, what, cut=0):
        pre = f'n=0; set -T; trap \'n=$((n+1)); [ $n != {cut} ] || kill -9 $$ $BASHPID\' DEBUG; ' if cut else ''
        return subprocess.run(['bash', '--posix', '-c', f'{pre}. {s.sh}', 'tool', what], capture_output=True, text=True)
    def power(s):
        """Off and on: /run and the device's memory are new, and the start image loads the normal driver."""
        for p in (s.r/'run').iterdir(): p.unlink()
        (s.r/'state').write_text('running\n'); (s.dev/'driver').unlink(missing_ok=True); (s.dev/'softmac_sta').unlink(missing_ok=True); (s.dev/'driver_override').write_text('\n'); s.udev()
    def udev(s): s.bind(FULL)
    def bind(s, d): (s.dev/'driver').unlink(missing_ok=True); (s.dev/'driver').symlink_to('../drivers/'+d); (s.dev/'net/wlan0').mkdir(parents=True, exist_ok=True)
    def boot(s): s.power(); return s.run('start') if s.next.exists() else None
    def shutdown(s): (s.r/'state').write_text('stopping\n'); s.run('stop')
    def driver(s): p = s.dev/'driver'; return os.path.basename(os.readlink(p)) if p.is_symlink() else ''
    def loads(s): p = s.r/'loads'; return p.read_text().split('\n')[:-1] if p.exists() else []
class T(unittest.TestCase):
    def on(self):
        m = Mac(); m.boot(); self.assertEqual(m.driver(), FULL); m.run('softmac'); return m
    def test_service_never_runs(self):
        m = self.on(); m.shutdown(); m.power(); self.assertEqual(m.driver(), FULL)
    def test_probe_fails(self):
        m = self.on(); m.shutdown(); (m.r/'no-probe').touch(); r = m.boot(); self.assertNotEqual(r.returncode, 0); self.assertEqual(m.driver(), FULL); m.shutdown(); self.assertFalse(m.next.exists())
    def test_normal_driver_refuses_to_stop(self):
        m = self.on(); self.assertNotIn('restart the Mac', m.run('status').stdout); m.shutdown(); (m.r/'refuses').touch(); r = m.boot()
        self.assertIn('restart the Mac', r.stderr); self.assertIn('restart the Mac', m.run('status').stdout); (m.r/'refuses').unlink(); m.shutdown(); m.boot(); self.assertEqual(m.driver(), FULL)
        self.assertNotIn('restart the Mac', m.run('status').stdout)
    def test_service_only_when_asked(self):
        m = Mac(); m.boot(); self.assertFalse((m.r/'enabled').exists()); m.run('status'); m.run('default'); self.assertFalse((m.r/'enabled').exists())
        m.run('softmac'); self.assertTrue((m.r/'enabled').exists()); m.run('default'); self.assertFalse((m.r/'enabled').exists())
        m = Mac(); m.boot(); (m.r/'noenable').touch(); self.assertNotEqual(m.run('softmac').returncode, 0); self.assertFalse(m.next.exists())
    def test_bound_but_the_probe_never_ends(self):
        m = self.on(); m.shutdown(); (m.r/'late-fail').touch(); r = m.boot(); self.assertNotEqual(r.returncode, 0); self.assertNotIn('is running', r.stdout)
    def test_soft_reboot(self):
        m = self.on(); m.shutdown(); m.boot(); m.shutdown(); (m.r/'state').write_text('running\n'); m.run('start'); self.assertEqual(m.driver(), SOFT); self.assertFalse(m.next.exists())
        m.shutdown(); self.assertTrue(m.next.exists()); m.boot(); self.assertEqual(m.driver(), SOFT); m.boot(); self.assertEqual(m.driver(), FULL)
        m = self.on(); m.run('start'); self.assertTrue(m.next.exists(), 'asked for with the normal driver running')
    def test_nothing_without_asking(self):
        m = Mac()
        for _ in range(3): m.boot(); self.assertEqual(m.driver(), FULL); m.run('start'); m.shutdown(); self.assertFalse(m.next.exists())
        self.assertEqual(m.loads(), [])
    def test_softmac_and_restarts(self):
        m = self.on(); self.assertEqual(m.driver(), FULL); m.shutdown()
        for _ in range(3): m.boot(); self.assertEqual(m.driver(), SOFT); self.assertFalse(m.next.exists()); m.shutdown(); self.assertTrue(m.next.exists())
        self.assertEqual(set(m.loads()), {SOFT+' ticket=no'})
    def test_crash_gives_the_normal_driver(self):
        m = self.on(); m.shutdown(); m.boot(); m.boot(); self.assertEqual(m.driver(), FULL); m.shutdown(); m.boot(); self.assertEqual(m.driver(), FULL)
    def test_default(self):
        m = self.on(); m.shutdown(); m.boot(); m.run('default'); m.shutdown(); m.boot(); self.assertEqual(m.driver(), FULL)
    def test_default_then_softmac_again(self):
        m = self.on(); m.shutdown(); m.boot(); m.run('default'); m.run('softmac'); m.shutdown(); m.boot(); self.assertEqual(m.driver(), SOFT)
    def test_normal_driver_resets_while_a_ticket_waits(self):
        m = self.on(); (m.dev/'driver').unlink(); m.udev(); self.assertEqual(m.driver(), FULL); m.run('start'); self.assertTrue(m.next.exists())
    def test_fault_then_shutdown(self):
        m = self.on(); m.shutdown(); m.boot(); (m.dev/'driver').unlink(); (m.dev/'driver_override').write_text('\n'); m.udev(); self.assertEqual(m.driver(), FULL)
        m.shutdown(); self.assertFalse(m.next.exists())
    def test_stopped_by_hand(self):
        m = self.on(); m.shutdown(); m.boot(); m.run('stop'); self.assertFalse(m.next.exists())
    def test_ticket_stays_on_a_read_only_disk(self):
        for why in ('readonly', 'nosync'):
            m = self.on(); m.shutdown(); (m.r/why).touch(); r = m.boot(); self.assertNotEqual(r.returncode, 0); self.assertNotIn(SOFT, ' '.join(m.loads())); self.assertEqual(m.driver(), FULL)
    def test_driver_missing_or_broken(self):
        m = self.on(); m.shutdown(); (m.r/('broken-'+SOFT)).touch(); m.boot(); self.assertEqual(m.driver(), FULL)
        m = Mac(); m.boot(); (m.r/'nomodule').touch(); self.assertNotEqual(m.run('softmac').returncode, 0); self.assertFalse(m.next.exists())
    def test_no_radio(self):
        m = Mac(); m.boot(); (m.dev/'device').write_text('0x7925\n'); self.assertNotEqual(m.run('softmac').returncode, 0); self.assertFalse(m.next.exists())
    def cut(self, n):
        m = self.on(); m.shutdown(); m.power(); r = m.run('start', n); early = m.next.exists()
        ok = all('ticket=no' in l for l in m.loads() if l.startswith(SOFT))
        if early and any(l.startswith(SOFT) for l in m.loads()): ok = False
        m.boot(); d = m.driver(); ok = ok and d == (SOFT if early else FULL)
        return r.returncode != -9, ok, early
    def test_power_cut_after_every_command(self):
        with cf.ThreadPoolExecutor(8) as p: got = list(p.map(self.cut, range(1, 141)))
        cuts = [g for g in got if not g[0]]
        self.assertEqual([g[0] for g in got], [False]*len(cuts) + [True]*(len(got)-len(cuts)), 'every command up to the last one'); self.assertTrue(got[-1][0])
        self.assertTrue(all(g[1] for g in got)); self.assertIn(True, [g[2] for g in cuts]); self.assertIn(False, [g[2] for g in cuts])
    def test_sync_before_loading(self):
        m = self.on(); m.shutdown(); (m.r/'log').write_text(''); m.boot(); log = (m.r/'log').read_text().split('\n')
        at = lambda w: next(i for i, l in enumerate(log) if l.startswith(w)); self.assertLess(at('rm'), at('sync')); self.assertLess(at('sync'), at('modprobe'))
if __name__ == '__main__': unittest.main()
