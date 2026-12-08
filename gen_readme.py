"""Genere README.md du TP5 a partir de resultats.json (produit par scenario.py)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
R = json.loads((ROOT / "resultats.json").read_text(encoding="utf-8"))


def _clean(o):
    if isinstance(o, dict):
        if "status" in o and isinstance(o["status"], str):
            o["status"] = o["status"].split()[0] if o["status"].strip() else o["status"]
            if o["status"] == "204":
                o["body"] = ""
        for v in o.values():
            _clean(v)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str) and re.fullmatch(r"\d{3}\s+\w+", v):
                o[i] = v.split()[0]
            else:
                _clean(v)


_clean(R)


def img(name, alt=""):
    return f"![{alt or name}](captures/{name})"


def det(title, names):
    names = [x for x in names if x]
    return "<details>\n<summary><b>📸 " + title + "</b></summary>\n\n" + "\n\n".join(img(x) for x in names) + "\n\n</details>\n"


def one(s, n=120):
    s = re.sub(r"\s+", " ", (s or "").strip()).replace("|", "\\|")
    return (s[: n - 1] + "…") if len(s) > n else s


def body(r, n=120):
    b = one(r.get("body", ""), n)
    return f"`{b}`" if b else "vide"


def jget(r, *keys):
    try:
        d = json.loads(r["body"])
        for k in keys:
            d = d[k]
        return d
    except Exception:
        return None


def sources(r):
    d = json.loads(r["body"])
    return [re.sub(r".*/", "", s["name"]) for s in d.get("propertySources", [])]


def env_sources(r):
    try:
        d = json.loads(r["body"])
    except Exception:
        return []
    out = []
    for ps in d.get("propertySources", []):
        if "property" in ps:
            out.append(f"{re.sub(r'.*calculatrice-config-repo/', '', ps['name'])} = {ps['property']['value']}")
    return out


def tab(rows, reqs, head="| N° | Requête | Statut | Réponse obtenue |"):
    out = [head, "|---|---|---|---|"]
    for i, (q, r) in enumerate(zip(reqs, rows), 1):
        out.append(f"| {i} | {q} | **{r.get('status')}** | {body(r)} |")
    return "\n".join(out)


def caps(rows):
    return [r.get("capture") for r in rows]


c5 = R["c5"]
c5_lines = []
for i, r in enumerate(c5, 1):
    u = r["url"].replace("http://localhost:9999", "")
    if u.endswith(".properties"):
        detail = "texte `.properties` fusionné : " + one(r["body"].replace("\n", " ; "), 160)
    else:
        d = json.loads(r["body"])
        mo = None
        for ps in d["propertySources"]:
            for k in ("calcul.max-operande", "historique.max-operations"):
                if k in ps["source"] and mo is None:
                    mo = f"{k} = {ps['source'][k]}"
        detail = f"profiles `{d['profiles']}`, label `{d['label'] or 'null'}`, version `{(d.get('version') or '')[:7]}` ; sources : " + " → ".join(f"`{s}`" for s in sources(r)) + (f" ; **{mo}**" if mo else "")
    c5_lines.append(f"| {i} | `{u}` | **{r['status']}** | {detail} |")
c5_table = "| N° | URL (préfixe http://localhost:9999) | Statut | Réponse obtenue |\n|---|---|---|---|\n" + "\n".join(c5_lines)

d6_bodies = [json.loads(b_) for b_ in R["d6"][0]["bodies"]]
d6_ports = " → ".join(str(x["port"]) for x in d6_bodies)
f2c = [json.loads(b_) for b_ in R["f2_config"]["bodies"]]
f2_seq = " → ".join(f"{x['port']}/{x['profil']}/max {x['maxOperande']}" for x in f2c)
f2s = " → ".join(f"{s} ({one(b_, 45)})" for s, b_ in zip(R["f2_somme"]["statuses"], R["f2_somme"]["bodies"]))

qe3a, qe3b = R["qe3_avant_commit"]["server"], R["qe3_apres_commit"]["server"]
msg = lambda d: next((ps["source"]["calcul.message"] for ps in d["propertySources"] if "calcul.message" in ps["source"]), None)
cfg = lambda t: json.loads(t[1]) if t[0] == 200 else t

_keep = []
for _l in (ROOT / "logs" / "d2-optional.log").read_text(encoding="utf-8", errors="ignore").splitlines():
    if re.search(r"Could not locate PropertySource|Tomcat started|Error creating bean|Could not resolve placeholder|APPLICATION FAILED", _l):
        _l = re.sub(r"^\S+\s+(\w+)\s+\d+ --- \[[^]]+\] \[\s*[^]]+\]\s*\S+\s*:\s*", r"\1 ", _l)
        _l = re.sub(r"ConfigServerConfigDataResource@\w+", "ConfigServerConfigDataResource", _l)
        if _l[:200] not in [k[:200] for k in _keep]:
            _keep.append(_l[:240])
D2_OPT = "\n".join(_keep[:6])

consoles = "\n".join(f"### {k}\n" + "\n".join(v) for k, v in R["consoles"].items())

md = f"""# TP5 Spring Cloud : configuration centralisée de la « Calculatrice » avec Spring Cloud Config

**Matière :** Architecture MicroServices, MPSRCC1, FSS, 2026-2027
**Étudiant :** Mahdi Ghozzi

| Outil | Version |
|---|---|
| JDK | 17 (Temurin 17.0.21) |
| Maven | 3.9.16 |
| Spring Boot | 4.0.9 |
| Spring Cloud | 2025.1.5 (Config Server/Client, Eureka, OpenFeign, Gateway) |
| springdoc-openapi | 3.0.3 |
| Git | 2.51 (dépôt de configuration local) |

> **Méthode.** Le script [`scenario.py`](scenario.py) rejoue **tout** le TP. Il lance les six programmes dans l'ordre, interroge le serveur de configuration, modifie et **valide** le dépôt Git (commits E.1, E.3 et question E.3), envoie chaque requête depuis le vrai **Swagger UI** (Microsoft Edge piloté par Playwright : *Try it out* → *Execute*) et capture la zone *Responses*. Les URL du serveur de configuration et d'Actuator sont capturées dans le navigateur. Toutes les valeurs des tableaux viennent de [`resultats.json`](resultats.json), produit pendant l'exécution. Le bandeau sombre de chaque capture indique l'auteur, l'heure et l'étape.

## Contenu du dépôt

```
calculatrice-spring-cloud/            projet parent : 5 modules
├── eureka-service/                   annuaire (8761), inchangé
├── config-service/                   NOUVEAU : serveur de configuration (9999), @EnableConfigServer
├── calcul-service/                   client config + Actuator ; ConfigController ; limite calcul.max-operande
├── historique-service/               client config + Actuator ; HistoriqueParams (@ConfigurationProperties) ; 409
└── gateway-service/                  passerelle (8888), routes dynamiques du TP4
calculatrice-config-repo.zip          dépôt Git de configuration, AVEC son dossier .git (historique)
scenario.py / gen_readme.py           rejeu automatique du TP / génération de ce README
captures/                             toutes les captures
```

Le dépôt de configuration est un dépôt Git **voisin** du projet, et non un sous-dossier. Il est rendu sous forme d'archive `calculatrice-config-repo.zip`, qui contient son dossier `.git`, comme demandé. Son contenu final :

| Fichier | Contenu |
|---|---|
| `application.properties` | réglages Eureka/LoadBalancer/forward-headers du TP4 (écrits **une seule fois**) + `calculatrice.equipe` |
| `calcul-service.properties` | `calcul.max-operande`, `calcul.message` |
| `calcul-service-dev.properties` / `-prod` | 100 / 1 000 000 |
| `historique-service.properties` | `historique.max-operations`, `historique.message` |
| `historique-service-dev.properties` / `-prod` | 3 / 1000 |

**`git log --oneline` du dépôt de configuration** (le plus récent en premier) :

```
{R["git_log"]}
```

## Construire et lancer sans IntelliJ (synthèse Q11)

```bash
cd calculatrice-spring-cloud
mvn clean package -DskipTests            # une seule commande : les 5 modules

java -jar eureka-service/target/eureka-service-0.0.1-SNAPSHOT.jar                                   # 1. annuaire
java -jar config-service/target/config-service-0.0.1-SNAPSHOT.jar \\
     --spring.cloud.config.server.git.uri=file:///CHEMIN/ABSOLU/calculatrice-config-repo           # 2. configuration
java -jar calcul-service/target/calcul-service-0.0.1-SNAPSHOT.jar --spring.profiles.active=dev       # 3. 8081 en dev
java -jar calcul-service/target/calcul-service-0.0.1-SNAPSHOT.jar --server.port=8083 --spring.profiles.active=prod
java -jar historique-service/target/historique-service-0.0.1-SNAPSHOT.jar --spring.profiles.active=dev
java -jar gateway-service/target/gateway-service-0.0.1-SNAPSHOT.jar                                  # 6. passerelle
```

On attend que chaque programme réponde avant de lancer le suivant. L'annuaire et le serveur de configuration doivent répondre **avant** les clients, puisque ceux-ci leur parlent pendant leur démarrage.

### Les six consoles (lignes `started on port` et `Located environment`)

{chr(10).join(f"![{c}](captures/consoles/{c})" + chr(10) for c in sorted(p.name for p in (ROOT / "captures" / "consoles").glob("*.png")))}

<details><summary>Texte des lignes</summary>

```
{consoles}
```

</details>

---

## Partie A : questions de conception

1. **Pourquoi l'adresse du serveur de configuration ne vient-elle pas de l'annuaire ?** Le client de configuration est sollicité **pendant la préparation de l'environnement**, avant la création des beans. Le client Eureka n'existe donc pas encore. De plus, la configuration du client Eureka (`eureka.instance.*`) vient elle-même du serveur de configuration : il faudrait la configuration pour trouver l'annuaire, et l'annuaire pour trouver la configuration. Il faut donc un point de départ connu, écrit en local : `spring.config.import`. Le mode *discovery first* (`spring.cloud.config.discovery.enabled=true`) existe, mais il oblige à mettre l'adresse de l'annuaire en local et ajoute un aller-retour au démarrage.
2. **Panne du serveur de configuration.** Les programmes **déjà démarrés** continuent de fonctionner : la configuration n'est lue qu'au démarrage (et au refresh), puis elle reste en mémoire. Les calculs continuent donc. En revanche, un `calcul-service` **relancé** pendant la panne ne reçoit rien. Avec `optional:`, il démarre sur sa seule configuration locale, puis échoue parce que `calcul.max-operande` est introuvable. Sans `optional:`, il refuse de démarrer. Vérifié à la question D.2.
3. **Refresh sur la seule instance 8081.** À travers la passerelle, `GET /calcul/config` renvoie alternativement la **nouvelle** valeur (8081) et l'**ancienne** (8083). Pour une même requête, le client reçoit donc des réponses différentes selon l'instance choisie par le répartiteur. Le comportement devient incohérent, et même non déterministe pour le client. Toutes les instances doivent être rafraîchies, d'où Spring Cloud Bus (synthèse Q5). Observé en E.2 : après le refresh de 8081 seulement, 8081 accepte 1500 + 1 et 8083 le refuse encore.

## Partie B : le dépôt Git de configuration

Dépôt créé dans `calculatrice-config-repo/` (voisin du projet), puis `git init`, `git add .` et `git commit` : `{R["git_initial"]}`.

**Question B.1.** Les deux instances reçoivent **la même ligne** non substituée : `eureka.instance.instance-id=${{spring.application.name}}:${{server.port}}`. Le serveur ne remplace pas les `${{...}}`. Chaque instance la résout **dans son propre environnement** :
- `spring.application.name` vient de son `application.properties` **local** (`calcul-service`) ;
- `server.port` vient du fichier local (8081) pour la première instance, et de la **ligne de commande** (`--server.port=8083`) pour la seconde.

On obtient donc `calcul-service:8081` et `calcul-service:8083`, comme au TP4. Le tableau de bord Eureka plus bas le montre.

## Partie C : le serveur de configuration

`config-service` (port 9999) : `@EnableConfigServer` et `spring.cloud.config.server.git.uri=file:///C:/Users/kash_talel/microservices/TP5/calculatrice-config-repo`. Il s'inscrit dans Eureka sous **CONFIG-SERVICE**.

### C.5 : API REST `/{{service}}/{{profil}}[/{{label}}]`

{c5_table}

{img(c5[1]["capture"], "GET /calcul-service/dev")}

{det("Captures des 8 requêtes de C.5", caps(c5))}

**Question C.1.** Le client retient **100**. `propertySources` est ordonnée **du plus spécifique au plus général**, et le client s'arrête à la première source qui définit la propriété. `calcul-service-dev.properties` (service + profil, priorité 3 du tableau A.2) l'emporte donc sur `calcul-service.properties` (service, priorité 4). C'est aussi ce que montre la requête 7 (`calcul.max-operande=100` dans la vue fusionnée).

**Question C.2.** C'est les deux. *Avantage* : un nouveau service, ou un service sans configuration propre, reçoit quand même les propriétés communes sans erreur, et on peut ajouter son fichier plus tard. *Inconvénient* : une **faute de frappe** dans `spring.application.name` (par exemple `calcul-servce`) passe **inaperçue** côté serveur. Le service reçoit seulement `application.properties` et démarre avec une configuration incomplète. Ici, il planterait sur `calcul.max-operande` introuvable, ce qui est un moindre mal. Une propriété optionnelle (`${{x:defaut}}`) masquerait l'erreur complètement. La 404 aurait l'avantage de signaler l'erreur tout de suite.

## Partie D : les clients

### D.4 : calcul-service client du serveur de configuration

Les cinq lignes Eureka/LoadBalancer/forward-headers ont été **retirées** du fichier local de `calcul-service` : elles viennent du dépôt. La console au démarrage :

```
{chr(10).join(R["d4_console"])}
```

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /calcul/config` | **{R["d4"][0]["status"]}** | {body(R["d4"][0], 200)} |
| 2 | `GET /calcul/somme` a=2, b=3 | **{R["d4"][1]["status"]}** | {body(R["d4"][1])} |
| 3 | `GET /calcul/somme` a=5000, b=1 | **{R["d4"][2]["status"]}** | {body(R["d4"][2])} |
| 4 | `GET /calcul/produit` a=1000, b=1000 | **{R["d4"][3]["status"]}** | {body(R["d4"][3])} (limite **inclusive**) |
| 5 | `/actuator/env/calcul.max-operande` | **{R["d4"][4]["status"]}** | {"; ".join("`"+x+"`" for x in env_sources(R["d4"][4]))} |
| 6 | `/actuator/env/eureka.instance.prefer-ip-address` | **{R["d4"][5]["status"]}** | {"; ".join("`"+x+"`" for x in env_sources(R["d4"][5]))} |

Traces de l'instance 8081 pendant ces requêtes : `{" ; ".join(R["d4_traces"])}`. La requête 3 n'a **aucune** trace : la limite est vérifiée avant.

{img(R["d4"][0]["capture"], "D.4 requête 1")}

{det("Captures D.4 (requêtes 2 à 6)", caps(R["d4"][1:]))}

Seconde instance (8083) : `GET /calcul/config` donne {body(R["d4_8083"], 200)}. C'est la même configuration, au port près (priorité 1 : la ligne de commande).

{det("Capture : configuration de l'instance 8083", [R["d4_8083"]["capture"]])}

**Question D.1.** Requêtes faites :
- `/actuator/env/server.port` : {"; ".join("`"+x+"`" for x in env_sources(R["d1_q"]["server.port"]))}. La valeur vient du fichier **local** (`application.properties` du `.jar`). Pour l'instance 8083, elle viendrait de `commandLineArgs`.
- `/actuator/env/spring.application.name` : {"; ".join("`"+x+"`" for x in env_sources(R["d1_q"]["spring.application.name"]))}. Elle vient aussi du fichier local, et ne **peut** pas venir du dépôt, puisque c'est le nom envoyé au serveur.

{det("Captures question D.1", [R["d1_q"]["server.port"]["capture"], R["d1_q"]["spring.application.name"]["capture"]])}

**Question D.2 : expérience, config-service arrêté.**

*Avec `optional:`*, le démarrage commence sans erreur de connexion bloquante. Il échoue ensuite **à la création des beans**, sur le `@Value` sans valeur par défaut :

```
{D2_OPT}
```

*Sans `optional:`* (`--spring.config.import=configserver:http://localhost:9999`), l'échec arrive **plus tôt**, dès la préparation de l'environnement, avant toute création de bean. Le message nomme directement le serveur de configuration :

```
{chr(10).join(R["d2_sans_optional"]) or "(voir logs)"}
```

Le second message est **plus clair** : il dit tout de suite que le serveur de configuration est injoignable, alors que le premier parle d'une propriété manquante et oblige à remonter la cause. **Conclusion** : un microservice qui lit une configuration indispensable dépend de son serveur de configuration **au démarrage** (pas pendant le fonctionnement). Ce serveur devient un composant critique, à rendre hautement disponible (plusieurs instances, dépôt Git distant). Sinon, il faut prévoir des valeurs de repli locales. `optional:` + `${{x:defaut}}` permet un démarrage dégradé.

### D.5 : historique-service et `@ConfigurationProperties`

`HistoriqueParams` (`@ConfigurationProperties(prefix = "historique")`, getters et setters Lombok), enregistré par `@EnableConfigurationProperties(HistoriqueParams.class)`. `OperationController` reçoit `params` par le constructeur `@RequiredArgsConstructor` du TP4 (rien à écrire) et répond **409** quand l'historique est plein.

{tab(R["d5"], ['`GET /operations/config`', '`POST /operations` `{{"operateur":"somme","a":8,"b":2}}`', '`POST /operations` `{{"operateur":"produit","a":5000,"b":2}}`', '`POST /operations` `{{"operateur":"division","a":7,"b":0}}`', '`GET /operations`'])}

La requête 3 montre une propriété du dépôt (`calcul.max-operande`) qui agit sur toute une chaîne d'appels : `historique-service` → OpenFeign → `calcul-service` répond 400, et le message est relayé par `catch (FeignException.BadRequest)`. `historique-service` ne connaît pas cette propriété.

{det("Captures D.5", caps(R["d5"]))}

### D.6 : à travers la passerelle

{img(R["d6_dashboard"], "Eureka : quatre services")}

| N° | Requête (préfixe http://localhost:8888) | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /calcul-service/calcul/config` (×4) | **{R["d6"][0]["status"]}** | ports successifs : **{d6_ports}** ; `maxOperande` = {", ".join(str(x["maxOperande"]) for x in d6_bodies)} |
| 2 | `GET /historique-service/operations/config` | **{R["d6"][1]["status"]}** | {body(R["d6"][1], 160)} |
| 3 | `GET /config-service/calcul-service/default` | **{R["d6"][2]["status"]}** | la réponse de C.5, requête 1 (sources : {", ".join("`"+s+"`" for s in sources(R["d6"][2]))}) |
| 4 | `GET /actuator/gateway/routes` | **{R["d6"][3]["status"]}** | routes : {", ".join("`"+x+"`" for x in re.findall(r'"route_id":"([^"]+)"', R["d6"][3]["body"]))} |

{det("Captures D.6", [R["d6"][0]["capture"]] + caps(R["d6"][1:]))}

**Question D.3. Protéger la configuration.**
1. **Ne pas exposer le serveur par la passerelle.** Exclure `CONFIG-SERVICE` des routes dynamiques (`discovery.locator.include-expression: serviceId != 'CONFIG-SERVICE'`) ou repasser en routes statiques, et n'ouvrir le port 9999 qu'au réseau interne. Ajouter aussi une **authentification** sur le serveur (Spring Security, *basic auth* : `spring.cloud.config.username/password` côté client).
2. **Chiffrer les valeurs sensibles** dans le dépôt : `password={{cipher}}AQB…` (points `/encrypt` et `/decrypt`, clé symétrique `encrypt.key` ou paire RSA). Le secret n'est alors jamais en clair dans Git. On peut aussi sortir complètement les secrets du dépôt, avec un backend **Vault**.

## Partie E : modifier la configuration sans redémarrer

### E.1 : commit dans le dépôt, le client n'est pas prévenu

`calcul.max-operande=2000`, puis `git commit -m "Limite de calcul-service relevee a 2000"`.

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET :9999/calcul-service/default` | **{R["e1"][0]["status"]}** | `calcul.max-operande` = **{jget(R["e1"][0], "propertySources", 0, "source", "calcul.max-operande")}**, version `{(jget(R["e1"][0], "version") or "")[:7]}` (le nouveau commit) |
| 2 | `GET /calcul/config` (8081) | **{R["e1"][1]["status"]}** | `maxOperande` = **{jget(R["e1"][1], "maxOperande")}** : pas encore relu |
| 3 | `GET /calcul/somme` a=1500, b=1 (8081) | **{R["e1"][2]["status"]}** | {body(R["e1"][2])} |

{det("Captures E.1", caps(R["e1"]))}

### E.2 : `POST /actuator/refresh`

Réponse du refresh sur 8081 :

{img(R["e2"][0]["capture"], "POST /actuator/refresh")}

| Requête | Statut | Réponse obtenue |
|---|---|---|
| `POST /actuator/refresh` (8081) | **{R["e2"][0]["status"]}** | {body(R["e2"][0])} |
| `GET /calcul/config` (8081) | **{R["e2"][1]["status"]}** | {body(R["e2"][1], 170)} |
| `GET /calcul/somme` 1500+1 (8081) | **{R["e2"][2]["status"]}** | {body(R["e2"][2])} |
| `GET /calcul/somme` 1500+1 (**8083**, pas rafraîchie) | **{R["e2"][3]["status"]}** | {body(R["e2"][3])} |
| `POST /actuator/refresh` (8083) | **{R["e2"][4]["status"]}** | {body(R["e2"][4])} |
| `GET /calcul/somme` 1500+1 (8083 après refresh) | **{R["e2"][5]["status"]}** | {body(R["e2"][5])} |

`GET /calcul/config` **avant** et **après** le refresh (8081) :

{img(R["e1"][1]["capture"], "Avant refresh")}

{img(R["e2"][1]["capture"], "Après refresh")}

{det("Autres captures E.2", caps(R["e2"][2:]))}

**Question E.1.** Le serveur de configuration ne garde **rien en mémoire** entre deux requêtes : il relit le dépôt à chaque `GET /{{service}}/{{profil}}`, ce qu'a montré la requête E.1-1. C'est le **client** qui a lu sa configuration une seule fois, au démarrage, et la garde dans son environnement et ses beans. C'est donc à lui qu'il faut demander de la relire.

### E.3 : `@ConfigurationProperties` contre `@Value`

Commit : `historique.max-operations=2` et `calculatrice.equipe=… (modification E.3)`. `POST /actuator/refresh` sur 8082 renvoie {body(R["e3_refresh"])}.

{tab(R["e3"], ['`GET /operations/config`', '`POST /operations` `{{"operateur":"somme","a":1,"b":1}}`', '`POST /operations` `{{"operateur":"somme","a":2,"b":2}}`', '`DELETE /operations/1`', '`POST /operations` `{{"operateur":"somme","a":2,"b":2}}`'])}

À la requête 1, `maxOperations` vaut **{jget(R["e3"][0], "maxOperations")}** et le message est le nouveau : le bean `@ConfigurationProperties` a été re-rempli. Mais `equipe` vaut encore **« {jget(R["e3"][0], "equipe")} »** : c'est un `@Value` dans un bean **sans** `@RefreshScope`, il n'est pas relu.

Après un refresh de chaque instance de `calcul-service`, `GET /calcul/config` donne `equipe` = **« {jget(R["e3_calcul"][0], "equipe")} »** (8081) et **« {jget(R["e3_calcul"][1], "equipe")} »** (8083). Il est bien mis à jour, parce que `ConfigController` est `@RefreshScope`.

{img(R["e3"][0]["capture"], "E.3 requête 1")}

{det("Captures E.3", caps(R["e3"][1:]) + [R["e3_refresh"]["capture"]] + caps(R["e3_calcul"]))}

**Question E.2.**

| Lecture de la propriété | Relue après `/actuator/refresh` ? |
|---|---|
| `@Value` dans un bean `@RefreshScope` | **Oui** : le bean est détruit et recréé au prochain appel, ses `@Value` sont réévalués |
| `@Value` dans un bean ordinaire (singleton) | **Non** : la valeur injectée au démarrage reste jusqu'au redémarrage |
| Attribut d'un bean `@ConfigurationProperties` | **Oui** : le bean est re-lié (setters rappelés) sur le même objet, sans `@RefreshScope` |

**Règle de conception** : regrouper toute la configuration modifiable à chaud dans des classes `@ConfigurationProperties` (avec setters), ou la lire dans des beans `@RefreshScope`. Il ne faut jamais lire une propriété « à chaud » par `@Value` dans un singleton ordinaire. Les autres beans lisent ensuite ces valeurs **à chaque utilisation**, sans en faire une copie.

**Question E.3 : expérience, modification non validée.** `calcul.message` a été modifié sans commit (`git status --short` : `{R["qe3_status"]}`).

| | Valeur servie par `:9999/calcul-service/default` | `version` | `GET /calcul/config` (8081) après refresh |
|---|---|---|---|
| Avant le commit | « {msg(qe3a)} » | `{(qe3a.get("version") or "")[:7]}` | `message` = « {cfg(R["qe3_config_avant"]).get("message") if isinstance(cfg(R["qe3_config_avant"]), dict) else cfg(R["qe3_config_avant"])} » ; refresh : `{R["qe3_refresh_avant"][1]}` |
| Après le commit | « {msg(qe3b)} » | `{(qe3b.get("version") or "")[:7]}` | `message` = « {cfg(R["qe3_config_apres"]).get("message") if isinstance(cfg(R["qe3_config_apres"]), dict) else cfg(R["qe3_config_apres"])} » ; refresh : `{R["qe3_refresh_apres"][1]}` |

{det("Captures question E.3", [R["qe3_avant_commit"]["capture"], R["qe3_apres_commit"]["capture"]])}

**Conclusion : ce n'est pas ce que je pensais.** J'attendais que le serveur ne serve que l'état validé. L'expérience montre le contraire avec un dépôt local `file:///`. Spring Cloud Config **n'en fait pas de clone** : il lit directement la **copie de travail**. Il a donc servi la modification **non validée** (ligne « Avant le commit »), et le refresh de 8081 l'a appliquée (`["calcul.message"]`). Pire, la réponse annonçait toujours `version` = `cbbd8b5`, l'identifiant du **dernier commit**, alors que le contenu servi n'était pas celui de ce commit. Après le commit, seule la `version` change (`96cebf6`), et le refresh ne signale plus que `config.client.version`.

On en tire trois leçons :
1. Avec un dépôt local, un brouillon en cours d'édition peut partir en production au prochain refresh. `version` ne permet alors plus de savoir ce qui est réellement servi, et l'historique Git ne contient pas la configuration appliquée.
2. Le commit garde son rôle de traçabilité et d'annulation (`git revert`), mais **il ne protège pas** contre une modification non validée quand le serveur lit le même dossier.
3. En production, on fait pointer le serveur vers un dépôt **distant** (`https://…` ou `ssh://…`). Le serveur le **clone** dans un dossier temporaire et le met à jour par *fetch*. Il ne voit alors que ce qui a été validé **et poussé** (`git push`), et `version` correspond exactement au contenu servi. Le dépôt `file:///` est une facilité de TP.

## Partie F : profils dev et prod

### F.1 : instance 8081 en `dev`

```
{chr(10).join(R["f1_console"])}
```

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /calcul/config` | **{R["f1"][0]["status"]}** | {body(R["f1"][0], 170)} |
| 2 | `GET /calcul/somme` a=150, b=1 | **{R["f1"][1]["status"]}** | {body(R["f1"][1])} |
| 3 | `GET /calcul/somme` a=99, b=1 | **{R["f1"][2]["status"]}** | {body(R["f1"][2])} |
| 4 | `/actuator/env/calcul.max-operande` | **{R["f1"][3]["status"]}** | {"; ".join("`"+x+"`" for x in env_sources(R["f1"][3]))} (la première l'emporte) |

{det("Captures F.1", caps(R["f1"]))}

### F.2 : instance 8083 en `prod`, à travers la passerelle

```
{chr(10).join(R["f2_console"])}
```

Instance 8083 seule : {body(R["f2_8083"], 170)}.

**Deux réponses consécutives** de `GET :8888/calcul-service/calcul/config` (Swagger UI de la passerelle, deux clics sur *Execute*) :

{"".join(chr(10) + img(c) + chr(10) for c in R["f2_config"]["captures"])}

| N° | Requête (préfixe http://localhost:8888/calcul-service) | Réponses obtenues (six exécutions) |
|---|---|---|
| 1 | `GET /calcul/config` | {f2_seq} |
| 2 | `GET /calcul/somme` a=500, b=1 | {f2s} |

{det("Capture du 6e envoi de la requête 2", [R["f2_somme"]["capture"]])}

La requête 2 montre ce qu'il **ne faut pas faire** : derrière un même nom de service et un même répartiteur, la même requête est tantôt acceptée, tantôt refusée. Les profils servent à distinguer des **environnements**, pas des instances d'un même environnement.

### F.3 : historique-service en `dev`

```
{chr(10).join(R["f3_console"])}
```

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /operations/config` | **{R["f3"][0]["status"]}** | {body(R["f3"][0], 170)} |
| 2 à 4 | `POST /operations` `{{"operateur":"somme","a":1,"b":1}}` ×3 | **{" / ".join(r["status"] for r in R["f3"][1:4])}** | ids {", ".join(str(jget(r, "id")) for r in R["f3"][1:4])} |
| 5 | `POST /operations` (4e) | **{R["f3"][4]["status"]}** | {body(R["f3"][4])} |
| 6 | `GET :9999/historique-service/dev` | **{R["f3"][5]["status"]}** | {" ; ".join(f"`{s}` : historique.max-operations = {ps['source'].get('historique.max-operations', '—')}" for s, ps in zip(sources(R["f3"][5]), json.loads(R["f3"][5]["body"])["propertySources"]))} |

{det("Captures F.3", caps(R["f3"]))}

État final, laissé comme demandé : 8081 en `dev`, 8083 en `prod`, `historique-service` en `dev`.

{img(R["dashboard_final"], "Eureka final")}

**Question F.1.** L'instance `prod` reçoit **trois** sources : `calcul-service-prod.properties` (les deux lignes `calcul.*`), puis `calcul-service.properties`, puis `application.properties`. `calculatrice.equipe` et les réglages `eureka.instance.*` viennent de `application.properties` du dépôt, commun à tous. Il ne fallait **pas** les recopier : un fichier de profil ne contient que ce qui **diffère** du cas général. Les recopier ferait réapparaître le problème n°1 du TP (la duplication).

**Question F.2.** Il faut créer `application-prod.properties` dans le dépôt, puis le valider par un commit :

```properties
eureka.instance.lease-renewal-interval-in-seconds=30
eureka.instance.lease-expiration-duration-in-seconds=90
```

Le serveur sert `application-{{profil}}.properties` à **tous** les services lancés dans ce profil, avec une priorité supérieure à `application.properties`. Les autres profils ne sont pas touchés. On pourrait aussi simplement *supprimer* ces deux lignes de `application.properties` pour revenir aux valeurs par défaut, mais cela changerait **tous** les profils.

---

## Questions de synthèse

**1. Tableau A.3 : où chaque différence a été observée**

| Aspect | Étape |
|---|---|
| Six programmes + un dépôt Git | B.2, C.5, D.6 (tableau de bord : 4 services, 5 instances) |
| Dépendances config-server / starter-config + actuator | C.1, D.1, D.5 |
| Propriétés hors des `.jar` | D.2 (fichier local réduit), D.4 requête 6 (`prefer-ip-address` vient du dépôt) |
| Réglages communs écrits une fois | B.1 (`application.properties` du dépôt), F.1 question |
| Changer une valeur : commit + refresh | E.1, E.2 |
| Profils dev / prod | C.5 (requêtes 2-3), F.1, F.2, F.3 |
| Historique des modifications (`git log`, `version`) | B.2, E.1 requête 1, question E.3 |
| `@RefreshScope` / `@ConfigurationProperties` | D.3, D.5, E.2, E.3 |
| Points Actuator sur les microservices | D.4 (env), E.2 (refresh) |
| Ordre de lancement annuaire → config → … | D.4, question D.2 |

**2. Démarrage d'`historique-service` avec `--spring.profiles.active=dev`**

```
1. JVM -> lit application.properties DU JAR : spring.application.name=historique-service, server.port=8082,
   spring.config.import=optional:configserver:http://localhost:9999, adresse Eureka, Actuator
   + ligne de commande : spring.profiles.active=dev  -> "The following 1 profile is active: dev"
2. HTTP GET http://localhost:9999/historique-service/dev   -> config-service
      config-service lit dans le depot Git (commit HEAD de main) :
        historique-service-dev.properties   historique.max-operations=3
        historique-service.properties       historique.max-operations=2   (valeur de E.3)
        application.properties              eureka.instance.*, loadbalancer, forward-headers, equipe
      -> JSON {{version: <commit>, propertySources:[dev, service, commun]}}
   "Located environment: name=historique-service, profiles=[dev], version=..."
3. Environnement obtenu, par priorite decroissante :
      commandLineArgs > configserver:...-dev.properties > configserver:historique-service.properties
      > configserver:application.properties > application.properties du jar > defauts
   historique.max-operations -> 3 (premiere source qui la definit : le fichier -dev)
4. Creation des beans : HistoriqueParams lie historique.* (maxOperations=3) ; Feign ; controleurs
5. HTTP vers eureka-service :8761 : inscription (POST /eureka/apps/HISTORIQUE-SERVICE, instance-id
   historique-service:8082 calcule avec les reglages recus a l'etape 2), puis telechargement du registre
6. Tomcat started on port 8082 ; ensuite : battements de coeur toutes les 5 s, registre toutes les 5 s
```

**3. Les trois propriétés locales.**
- `spring.application.name` est le `{{service}}` de la requête au serveur : il faut le connaître **avant** de l'interroger.
- `spring.config.import` est l'**adresse** du serveur : on ne peut pas la demander au serveur.
- `server.port` : les instances d'un même service partagent le même nom, donc le même fichier du dépôt, mais ont chacune leur port. On le fixe localement ou en ligne de commande. Dans le dépôt, il imposerait le même port à toutes les instances.

**4. `optional:`.** *Avantage* : le microservice peut démarrer même si le serveur de configuration est arrêté, s'il a des valeurs de repli. Cela évite une dépendance dure au démarrage, ce qui est pratique en développement. *Inconvénient* : en cas de panne, il démarre avec une configuration **incomplète ou différente** de celle attendue. Au mieux, il échoue plus loin avec un message trompeur (`Could not resolve placeholder`), comme vu en D.2. Au pire, il tourne silencieusement avec de mauvaises valeurs. **En production**, je retirerais `optional:` (comportement *fail fast*), avec `spring.cloud.config.retry` pour tolérer un serveur qui démarre un peu plus tard. Il vaut mieux qu'une instance refuse de démarrer plutôt qu'elle serve avec une mauvaise configuration.

**5. Spring Cloud Bus.** Il relie toutes les instances par un **courtier de messages** (*message broker*) : **RabbitMQ** ou **Kafka** (`spring-cloud-starter-bus-amqp` / `-kafka`). On envoie un seul `POST /actuator/**busrefresh**` (qui remplace `/actuator/refresh`) à n'importe quelle instance, ou au serveur. Un événement `RefreshRemoteApplicationEvent` est alors publié sur le bus, et **toutes** les instances abonnées se rafraîchissent. Avec `spring-cloud-config-monitor`, un *webhook* Git (push sur GitHub) peut même déclencher ce rafraîchissement automatiquement.

**6. `@Value` + `@RefreshScope` contre `@ConfigurationProperties`.**

| | `@Value` + `@RefreshScope` | `@ConfigurationProperties` |
|---|---|---|
| Écriture | une annotation par propriété, nom en chaîne `${{...}}` répété | une classe par préfixe, attributs typés, relaxed binding (`max-operations` → `maxOperations`) |
| Conversion de types | simple (int, String…), par champ | complète : listes, maps, durées (`5s`), objets imbriqués, validation `@Validated` |
| Absence de la propriété | échec au démarrage (sauf `${{x:defaut}}`) | valeur par défaut Java, pas d'échec |
| Au refresh | le bean entier est **recréé** (proxy) au prochain appel | le **même** objet est re-lié (setters) |
| Préférable quand… | une ou deux valeurs isolées, dans un contrôleur | un groupe cohérent de réglages, réutilisé par plusieurs beans |

**7. Chiffrement.** Dans le dépôt, on écrit `cle={{cipher}}AQB9f…`. La valeur chiffrée s'obtient par `POST /encrypt` sur le serveur. La **clé** est détenue par le **serveur de configuration** : clé symétrique `encrypt.key`, ou paire RSA dans un *keystore* (`encrypt.key-store.*`). Elle n'est jamais dans le dépôt. Par défaut, la valeur est **déchiffrée par le serveur au moment où il répond** : le client reçoit la valeur en clair, d'où l'importance de protéger le transport (HTTPS) et l'accès au serveur. Avec `spring.cloud.config.server.encrypt.enabled=false`, le serveur renvoie la valeur chiffrée et c'est le **client**, qui possède alors la clé, qui la déchiffre.

**8. Passerelle et annuaire clients du serveur de configuration.** Pour la passerelle :
1. ajouter `spring-cloud-starter-config` (et Actuator, déjà présent) au `pom.xml` ;
2. dans son `application.yml` local, ne garder que `spring.application.name`, `server.port`, `spring.config.import: optional:configserver:http://localhost:9999` et `eureka.client.service-url.defaultZone` ;
3. créer `gateway-service.yml` (ou `.properties`) dans le dépôt avec les routes, le *discovery locator*, `springdoc.*`, `management.*`, `trusted-proxies`. Les réglages Eureka et LoadBalancer viennent déjà de `application.properties` du dépôt.

On y gagnerait la **suppression de la dernière duplication** (réglages Eureka) et des routes **modifiables à chaud** : Spring Cloud Gateway recharge ses routes sur un `RefreshRoutesEvent`, déclenché par `/actuator/refresh`. On pourrait aussi avoir des routes différentes par profil. L'**annuaire** pourrait techniquement être client lui aussi, à condition que le serveur de configuration démarre avant lui et n'ait pas besoin de lui pour être trouvé. C'est déconseillé : cela crée une dépendance circulaire au démarrage (config-service s'inscrit dans Eureka), alors que l'annuaire, avec 5 propriétés stables, n'y gagne presque rien.

**9. Revenir en arrière.** Côté dépôt, `git log --oneline` permet de repérer le commit fautif, puis `git revert <id>` crée un **nouveau** commit qui annule la modification (l'historique est conservé). Côté microservices, il suffit d'**un `POST /actuator/refresh` par instance concernée** (ou un seul `busrefresh` avec Spring Cloud Bus), sans recompilation ni redémarrage. `config.client.version` dans la réponse du refresh, comme `version` côté serveur, permet de vérifier que chaque instance sert bien le commit attendu. Avec les 2 instances de ce TP, cela fait **1 commande Git + 2 refresh**.

**10. Mode `native`.** On perd tout ce que Git apporte : l'**historique** (qui, quand, quoi), la `version` servie (pas d'identifiant de commit), le **retour arrière** (`git revert`), les **labels** (branches et tags par environnement ou version, le 3e segment de l'URL), la revue de code (*pull requests*) et la réplication facile vers un dépôt distant. Le mode natif suffit pour le **développement local**, les tests automatisés ou une démonstration : un seul développeur, une configuration jetable, aucune exigence de traçabilité. Il convient aussi quand les fichiers sont déjà gérés par un autre outil, par exemple montés par Kubernetes (ConfigMap).

**11.** Voir « Construire et lancer sans IntelliJ » en tête de ce document.
"""
(ROOT / "README.md").write_text(md, encoding="utf-8")
print("README ok", len(md))
