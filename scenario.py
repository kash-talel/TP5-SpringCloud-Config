"""Scenario complet du TP5 : rejoue toutes les etapes, produit captures/ + resultats.json.

Lance lui-meme les six programmes (dans l'ordre), modifie et valide le depot de configuration
(commits E.1 et E.3), envoie les requetes depuis les vrais Swagger UI (Playwright + Edge).
Usage (Git Bash) : python scenario.py
"""
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent / "tools"))
from swagger import Browser, repeat  # noqa: E402

CAP = ROOT / "captures"; CAP.mkdir(exist_ok=True)
LOGS = ROOT / "logs"; LOGS.mkdir(exist_ok=True)
REPO = ROOT / "calculatrice-config-repo"
J = "calculatrice-spring-cloud/{m}/target/{m}-0.0.1-SNAPSHOT.jar"
RES = {}
n = 0


def sh(cmd):
    return subprocess.run(["bash", "-c", f"cd '{ROOT.as_posix()}' && source ../tools/svc.sh && SVC_DIR=$PWD/logs && {cmd}"],
                          capture_output=True, text=True).stdout


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True).stdout.strip()


def cap(name):
    global n
    n += 1
    return CAP / f"{n:02d}-{name}.png"


def http(url, method="GET"):
    try:
        req = urllib.request.Request(url, method=method)
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except Exception as e:
        return 0, str(e)


def wait_http(url, timeout=150, ok=(200,)):
    t = time.time()
    while time.time() - t < timeout:
        if http(url)[0] in ok:
            return True
        time.sleep(1)
    raise SystemExit(f"timeout {url}")


def start(log, module, *args):
    sh(f"svc_start {log} {J.format(m=module)} {' '.join(args)}")


def stop(port):
    sh(f"svc_kill_port {port}")


def log_lines(log, pattern):
    f = LOGS / f"{log}.log"
    txt = f.read_text(encoding="utf-8", errors="ignore") if f.exists() else ""
    return [re.sub(r"^\S+\s+(\w+)\s+\d+ --- \[[^]]+\] \[\s*[^]]+\]\s*\S+\s*:\s*", r"\1 ", l)
            for l in txt.splitlines() if re.search(pattern, l)]


def wait_log(log, pattern, timeout=120):
    t = time.time()
    while time.time() - t < timeout:
        if log_lines(log, pattern):
            return True
        time.sleep(1)
    return False


def run(b, key, ui, method, path, params=None, body=None, definition=None, label="", shot=True):
    r = b.swagger_exec(ui, method, path, params=params, body=body, definition=definition,
                       out=cap(key) if shot else None, label=label)
    r["capture"] = f"{n:02d}-{key}.png" if shot else None
    print(key, r["status"], re.sub(r"\s+", " ", r["body"])[:110])
    return r


def browse(b, key, url, label=""):
    out = cap(key)
    b.page_shot(url, out, full_page=True)
    st, body = http(url)
    print(key, st, re.sub(r"\s+", " ", body)[:110])
    return {"url": url, "status": str(st), "body": body, "capture": out.name}


def edit_repo(file, replacements):
    p = REPO / file
    s = p.read_text(encoding="utf-8")
    for k, v in replacements.items():
        s = re.sub(rf"(?m)^{re.escape(k)}=.*$", f"{k}={v}", s)
    p.write_text(s, encoding="utf-8")


C81, C83, H82, G = ("http://localhost:8081/swagger-ui.html", "http://localhost:8083/swagger-ui.html",
                    "http://localhost:8082/swagger-ui.html", "http://localhost:8888/swagger-ui.html")


def main():
    for p in (8888, 8082, 8083, 8081, 9999, 8761):
        stop(p)
    start("eureka", "eureka-service"); wait_http("http://localhost:8761")
    start("config", "config-service"); wait_http("http://localhost:9999/actuator/health")
    RES["git_initial"] = git("log", "--oneline")

    with Browser() as b:
        # ---------------- C.5 : API REST du serveur de configuration
        urls = ["/calcul-service/default", "/calcul-service/dev", "/calcul-service/prod", "/historique-service/dev",
                "/application/default", "/inconnu-service/default", "/calcul-service-dev.properties",
                "/calcul-service/default/main"]
        RES["c5"] = [browse(b, f"c5-{i}-config{re.sub(r'[^a-z0-9]+', '-', u)}", "http://localhost:9999" + u)
                     for i, u in enumerate(urls, 1)]

        # ---------------- D.4 : calcul-service client du serveur
        start("calcul8081", "calcul-service"); wait_http("http://localhost:8081/calcul/config")
        RES["d4_console"] = log_lines("calcul8081", r"Fetching config|Located environment|registration status|Tomcat started")
        RES["d4"] = [
            run(b, "d4-1-config-8081", C81, "get", "/calcul/config", label="D.4 requete 1"),
            run(b, "d4-2-somme-2-3", C81, "get", "/calcul/somme", {"a": 2, "b": 3}, label="D.4 requete 2"),
            run(b, "d4-3-somme-5000-1", C81, "get", "/calcul/somme", {"a": 5000, "b": 1}, label="D.4 requete 3"),
            run(b, "d4-4-produit-1000-1000", C81, "get", "/calcul/produit", {"a": 1000, "b": 1000}, label="D.4 requete 4"),
            browse(b, "d4-5-env-calcul-max-operande", "http://localhost:8081/actuator/env/calcul.max-operande"),
            browse(b, "d4-6-env-eureka-prefer-ip", "http://localhost:8081/actuator/env/eureka.instance.prefer-ip-address"),
        ]
        RES["d4_traces"] = log_lines("calcul8081", r"^\[calcul-service:")
        start("calcul8083", "calcul-service", "--server.port=8083"); wait_http("http://localhost:8083/calcul/config")
        RES["d4_8083"] = run(b, "d4-config-8083", C83, "get", "/calcul/config", label="D.4 instance 8083")
        RES["d1_q"] = {k: browse(b, f"d1-env-{k}", f"http://localhost:8081/actuator/env/{k}")
                       for k in ("server.port", "spring.application.name")}

        # ---------------- Question D.2 : config-service arrete
        stop(9999)
        stop(8081); start("d2-optional", "calcul-service")
        time.sleep(25)
        RES["d2_optional"] = log_lines("d2-optional", r"Could not resolve|Fetching config|Connect Timeout|refused|APPLICATION FAILED|Error creating bean|Exception:|Could not locate")[:8]
        stop(8081)
        start("d2-sans-optional", "calcul-service", "--spring.config.import=configserver:http://localhost:9999")
        time.sleep(25)
        RES["d2_sans_optional"] = log_lines("d2-sans-optional", r"Could not resolve|Fetching config|Connect Timeout|refused|APPLICATION FAILED|Exception:|Could not locate|fail")[:8]
        stop(8081)
        start("config", "config-service"); wait_http("http://localhost:9999/actuator/health")
        start("calcul8081", "calcul-service"); wait_http("http://localhost:8081/calcul/config")

        # ---------------- D.5 : historique-service, @ConfigurationProperties
        start("historique", "historique-service"); wait_http("http://localhost:8082/operations/config")
        time.sleep(8)
        RES["d5"] = [
            run(b, "d5-1-config", H82, "get", "/operations/config", label="D.5 requete 1"),
            run(b, "d5-2-post-somme", H82, "post", "/operations", body='{"operateur":"somme","a":8,"b":2}', label="D.5 requete 2"),
            run(b, "d5-3-post-produit-5000", H82, "post", "/operations", body='{"operateur":"produit","a":5000,"b":2}', label="D.5 requete 3"),
            run(b, "d5-4-post-division-0", H82, "post", "/operations", body='{"operateur":"division","a":7,"b":0}', label="D.5 requete 4"),
            run(b, "d5-5-get-operations", H82, "get", "/operations", label="D.5 requete 5"),
        ]

        # ---------------- D.6 : a travers la passerelle
        start("gateway", "gateway-service"); wait_http("http://localhost:8888/actuator/gateway/routes")
        time.sleep(15)
        out = cap("d6-eureka-quatre-services"); b.page_shot("http://localhost:8761", out, full_page=False)
        RES["d6_dashboard"] = out.name
        r1 = repeat(b, lambda: [], G, "get", "/calcul/config", definition="calcul-service", n=4,
                    out=cap("d6-1-gateway-calcul-config-x4"), label="D.6 requete 1 (4 envois)")
        RES["d6"] = [{"status": r1[-1]["status"], "bodies": [x["body"] for x in r1], "capture": f"{n:02d}-d6-1-gateway-calcul-config-x4.png"}]
        print("d6-1", [re.sub(r"\s+", " ", x["body"])[:60] for x in r1])
        RES["d6"].append(run(b, "d6-2-gateway-historique-config", G, "get", "/operations/config", definition="historique-service", label="D.6 requete 2"))
        RES["d6"].append(browse(b, "d6-3-gateway-config-service", "http://localhost:8888/config-service/calcul-service/default"))
        RES["d6"].append(browse(b, "d6-4-gateway-routes", "http://localhost:8888/actuator/gateway/routes"))

        # ---------------- E.1 : modifier le depot
        edit_repo("calcul-service.properties", {"calcul.max-operande": "2000", "calcul.message": "Limite relevee a 2000 (modification E.1)"})
        git("add", "."); git("commit", "-q", "-m", "Limite de calcul-service relevee a 2000")
        RES["git_e1"] = git("log", "--oneline")
        RES["e1"] = [
            browse(b, "e1-1-config-server-2000", "http://localhost:9999/calcul-service/default"),
            run(b, "e1-2-config-8081-avant-refresh", C81, "get", "/calcul/config", label="E.1 requete 2 (avant refresh)"),
            run(b, "e1-3-somme-1500-avant-refresh", C81, "get", "/calcul/somme", {"a": 1500, "b": 1}, label="E.1 requete 3 (avant refresh)"),
        ]
        # ---------------- E.2 : refresh
        RES["e2"] = [
            run(b, "e2-refresh-8081", C81, "post", "/actuator/refresh", label="E.2 POST /actuator/refresh (8081)"),
            run(b, "e2-config-8081-apres-refresh", C81, "get", "/calcul/config", label="E.2 apres refresh"),
            run(b, "e2-somme-1500-apres-refresh", C81, "get", "/calcul/somme", {"a": 1500, "b": 1}, label="E.2 apres refresh"),
            run(b, "e2-somme-1500-instance-8083", C83, "get", "/calcul/somme", {"a": 1500, "b": 1}, label="E.2 instance 8083 non rafraichie"),
            run(b, "e2-refresh-8083", C83, "post", "/actuator/refresh", label="E.2 POST /actuator/refresh (8083)"),
            run(b, "e2-somme-1500-8083-apres", C83, "get", "/calcul/somme", {"a": 1500, "b": 1}, label="E.2 8083 apres refresh"),
        ]
        # ---------------- E.3 : @ConfigurationProperties contre @Value
        edit_repo("historique-service.properties", {"historique.max-operations": "2", "historique.message": "Limite abaissee a 2 (modification E.3)"})
        edit_repo("application.properties", {"calculatrice.equipe": "Equipe Calculatrice - FSS (modification E.3)"})
        git("add", "."); git("commit", "-q", "-m", "Limite d'historique-service abaissee a 2, nom d'equipe modifie")
        RES["e3_refresh"] = run(b, "e3-refresh-8082", H82, "post", "/actuator/refresh", label="E.3 POST /actuator/refresh (8082)")
        RES["e3"] = [
            run(b, "e3-1-config", H82, "get", "/operations/config", label="E.3 requete 1"),
            run(b, "e3-2-post-somme-1-1", H82, "post", "/operations", body='{"operateur":"somme","a":1,"b":1}', label="E.3 requete 2"),
            run(b, "e3-3-post-somme-2-2-plein", H82, "post", "/operations", body='{"operateur":"somme","a":2,"b":2}', label="E.3 requete 3"),
            run(b, "e3-4-delete-1", H82, "delete", "/operations/{id}", {"id": 1}, label="E.3 requete 4"),
            run(b, "e3-5-post-somme-2-2", H82, "post", "/operations", body='{"operateur":"somme","a":2,"b":2}', label="E.3 requete 5"),
        ]
        RES["e3_calcul"] = []
        for ui, port in ((C81, 8081), (C83, 8083)):
            run(b, f"e3-refresh-{port}", ui, "post", "/actuator/refresh", label=f"E.3 refresh {port}", shot=False)
            RES["e3_calcul"].append(run(b, f"e3-config-{port}-equipe", ui, "get", "/calcul/config", label=f"E.3 equipe ({port})"))

        # ---------------- Question E.3 : modification NON validee
        edit_repo("calcul-service.properties", {"calcul.message": "Modification non validee (question E.3)"})
        RES["qe3_status"] = git("status", "--short")
        s, body = http("http://localhost:9999/calcul-service/default")
        RES["qe3_avant_commit"] = {"server": json.loads(body), "capture": browse(b, "qe3-serveur-avant-commit", "http://localhost:9999/calcul-service/default")["capture"]}
        RES["qe3_refresh_avant"] = http("http://localhost:8081/actuator/refresh", "POST")
        RES["qe3_config_avant"] = http("http://localhost:8081/calcul/config")
        git("add", "."); git("commit", "-q", "-m", "Question E.3 : message modifie puis valide")
        s, body = http("http://localhost:9999/calcul-service/default")
        RES["qe3_apres_commit"] = {"server": json.loads(body), "capture": browse(b, "qe3-serveur-apres-commit", "http://localhost:9999/calcul-service/default")["capture"]}
        RES["qe3_refresh_apres"] = http("http://localhost:8081/actuator/refresh", "POST")
        RES["qe3_config_apres"] = http("http://localhost:8081/calcul/config")
        http("http://localhost:8083/actuator/refresh", "POST")

        # ---------------- F.1 : 8081 en profil dev
        stop(8081); start("calcul8081-dev", "calcul-service", "--spring.profiles.active=dev")
        wait_http("http://localhost:8081/calcul/config")
        RES["f1_console"] = log_lines("calcul8081-dev", r"profile is active|Located environment")
        RES["f1"] = [
            run(b, "f1-1-config-dev", C81, "get", "/calcul/config", label="F.1 requete 1"),
            run(b, "f1-2-somme-150-1", C81, "get", "/calcul/somme", {"a": 150, "b": 1}, label="F.1 requete 2"),
            run(b, "f1-3-somme-99-1", C81, "get", "/calcul/somme", {"a": 99, "b": 1}, label="F.1 requete 3"),
            browse(b, "f1-4-env-max-operande-dev", "http://localhost:8081/actuator/env/calcul.max-operande"),
        ]
        # ---------------- F.2 : 8083 en profil prod, a travers la passerelle
        stop(8083); start("calcul8083-prod", "calcul-service", "--server.port=8083", "--spring.profiles.active=prod")
        wait_http("http://localhost:8083/calcul/config")
        RES["f2_console"] = log_lines("calcul8083-prod", r"profile is active|Located environment")
        RES["f2_8083"] = run(b, "f2-config-8083-prod", C83, "get", "/calcul/config", label="F.2 instance 8083")
        time.sleep(15)  # la passerelle doit voir les deux instances relancees
        shots = {}
        r = repeat(b, lambda: [], G, "get", "/calcul/config", definition="calcul-service", n=6, label="F.2 requete 1",
                   shot_each=lambda i: shots.setdefault(i, cap(f"f2-1-gateway-config-clic-{i}")) if i <= 2 else None)
        RES["f2_config"] = {"bodies": [x["body"] for x in r], "statuses": [x["status"] for x in r],
                            "captures": [p.name for p in shots.values()]}
        r = repeat(b, lambda: [], G, "get", "/calcul/somme", {"a": 500, "b": 1}, definition="calcul-service", n=6,
                   out=cap("f2-2-gateway-somme-500-x6"), label="F.2 requete 2 (6 envois)")
        RES["f2_somme"] = {"bodies": [x["body"] for x in r], "statuses": [x["status"] for x in r],
                           "capture": f"{n:02d}-f2-2-gateway-somme-500-x6.png"}
        print("f2", RES["f2_config"]["statuses"], RES["f2_somme"]["statuses"], [b_[:20] for b_ in RES["f2_somme"]["bodies"]])

        # ---------------- F.3 : historique-service en dev
        stop(8082); start("historique-dev", "historique-service", "--spring.profiles.active=dev")
        wait_http("http://localhost:8082/operations/config"); time.sleep(8)
        RES["f3_console"] = log_lines("historique-dev", r"profile is active|Located environment")
        RES["f3"] = [run(b, "f3-1-config-dev", H82, "get", "/operations/config", label="F.3 requete 1")]
        for i in range(2, 5):
            RES["f3"].append(run(b, f"f3-{i}-post", H82, "post", "/operations", body='{"operateur":"somme","a":1,"b":1}', label=f"F.3 requete {i}", shot=(i == 4)))
        RES["f3"].append(run(b, "f3-5-post-409", H82, "post", "/operations", body='{"operateur":"somme","a":1,"b":1}', label="F.3 requete 5"))
        RES["f3"].append(browse(b, "f3-6-config-server-historique-dev", "http://localhost:9999/historique-service/dev"))

        time.sleep(12)
        out = cap("eureka-final"); b.page_shot("http://localhost:8761", out, full_page=False); RES["dashboard_final"] = out.name

    RES["git_log"] = git("log", "--oneline")
    RES["consoles"] = {
        "eureka-service": log_lines("eureka", r"Tomcat started"),
        "config-service": log_lines("config", r"Tomcat started|registration status"),
        "calcul-service 8081 (dev)": log_lines("calcul8081-dev", r"profile is active|Located environment|Tomcat started"),
        "calcul-service 8083 (prod)": log_lines("calcul8083-prod", r"profile is active|Located environment|Tomcat started"),
        "historique-service 8082 (dev)": log_lines("historique-dev", r"profile is active|Located environment|Tomcat started"),
        "gateway-service": log_lines("gateway", r"Netty started"),
    }
    (ROOT / "resultats.json").write_text(json.dumps(RES, ensure_ascii=False, indent=2), encoding="utf-8")
    print("OK")


if __name__ == "__main__":
    main()
