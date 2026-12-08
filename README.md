# TP5 Spring Cloud : configuration centralisée de la « Calculatrice » avec Spring Cloud Config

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
96cebf6 Question E.3 : message modifie puis valide
cbbd8b5 Limite d'historique-service abaissee a 2, nom d'equipe modifie
fbbb049 Limite de calcul-service relevee a 2000
1b63a62 Configuration initiale de la calculatrice
```

## Construire et lancer sans IntelliJ (synthèse Q11)

```bash
cd calculatrice-spring-cloud
mvn clean package -DskipTests            # une seule commande : les 5 modules

java -jar eureka-service/target/eureka-service-0.0.1-SNAPSHOT.jar                                   # 1. annuaire
java -jar config-service/target/config-service-0.0.1-SNAPSHOT.jar \
     --spring.cloud.config.server.git.uri=file:///CHEMIN/ABSOLU/calculatrice-config-repo           # 2. configuration
java -jar calcul-service/target/calcul-service-0.0.1-SNAPSHOT.jar --spring.profiles.active=dev       # 3. 8081 en dev
java -jar calcul-service/target/calcul-service-0.0.1-SNAPSHOT.jar --server.port=8083 --spring.profiles.active=prod
java -jar historique-service/target/historique-service-0.0.1-SNAPSHOT.jar --spring.profiles.active=dev
java -jar gateway-service/target/gateway-service-0.0.1-SNAPSHOT.jar                                  # 6. passerelle
```

On attend que chaque programme réponde avant de lancer le suivant. L'annuaire et le serveur de configuration doivent répondre **avant** les clients, puisque ceux-ci leur parlent pendant leur démarrage.

### Les six consoles (lignes `started on port` et `Located environment`)

![01-eureka-service-8761.png](captures/consoles/01-eureka-service-8761.png)

![02-config-service-9999.png](captures/consoles/02-config-service-9999.png)

![03-calcul-service-8081-dev.png](captures/consoles/03-calcul-service-8081-dev.png)

![04-calcul-service-8083-prod.png](captures/consoles/04-calcul-service-8083-prod.png)

![05-historique-service-8082-dev.png](captures/consoles/05-historique-service-8082-dev.png)

![06-gateway-service-8888.png](captures/consoles/06-gateway-service-8888.png)


<details><summary>Texte des lignes</summary>

```
### eureka-service
INFO Tomcat started on port 8761 (http) with context path '/'
### config-service
INFO Tomcat started on port 9999 (http) with context path '/'
INFO DiscoveryClient_CONFIG-SERVICE/config-service:9999 - registration status: 204
### calcul-service 8081 (dev)
INFO The following 1 profile is active: "dev"
INFO Located environment: name=calcul-service, profiles=[default], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
INFO Located environment: name=calcul-service, profiles=[dev], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
INFO Tomcat started on port 8081 (http) with context path '/'
### calcul-service 8083 (prod)
INFO The following 1 profile is active: "prod"
INFO Located environment: name=calcul-service, profiles=[default], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
INFO Located environment: name=calcul-service, profiles=[prod], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
INFO Tomcat started on port 8083 (http) with context path '/'
### historique-service 8082 (dev)
INFO The following 1 profile is active: "dev"
INFO Located environment: name=historique-service, profiles=[default], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
INFO Located environment: name=historique-service, profiles=[dev], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
INFO Tomcat started on port 8082 (http) with context path '/'
### gateway-service
INFO Netty started on port 8888 (http)
```

</details>

---

## Partie A : questions de conception

1. **Pourquoi l'adresse du serveur de configuration ne vient-elle pas de l'annuaire ?** Le client de configuration est sollicité **pendant la préparation de l'environnement**, avant la création des beans. Le client Eureka n'existe donc pas encore. De plus, la configuration du client Eureka (`eureka.instance.*`) vient elle-même du serveur de configuration : il faudrait la configuration pour trouver l'annuaire, et l'annuaire pour trouver la configuration. Il faut donc un point de départ connu, écrit en local : `spring.config.import`. Le mode *discovery first* (`spring.cloud.config.discovery.enabled=true`) existe, mais il oblige à mettre l'adresse de l'annuaire en local et ajoute un aller-retour au démarrage.
2. **Panne du serveur de configuration.** Les programmes **déjà démarrés** continuent de fonctionner : la configuration n'est lue qu'au démarrage (et au refresh), puis elle reste en mémoire. Les calculs continuent donc. En revanche, un `calcul-service` **relancé** pendant la panne ne reçoit rien. Avec `optional:`, il démarre sur sa seule configuration locale, puis échoue parce que `calcul.max-operande` est introuvable. Sans `optional:`, il refuse de démarrer. Vérifié à la question D.2.
3. **Refresh sur la seule instance 8081.** À travers la passerelle, `GET /calcul/config` renvoie alternativement la **nouvelle** valeur (8081) et l'**ancienne** (8083). Pour une même requête, le client reçoit donc des réponses différentes selon l'instance choisie par le répartiteur. Le comportement devient incohérent, et même non déterministe pour le client. Toutes les instances doivent être rafraîchies, d'où Spring Cloud Bus (synthèse Q5). Observé en E.2 : après le refresh de 8081 seulement, 8081 accepte 1500 + 1 et 8083 le refuse encore.

## Partie B : le dépôt Git de configuration

Dépôt créé dans `calculatrice-config-repo/` (voisin du projet), puis `git init`, `git add .` et `git commit` : `1b63a62 Configuration initiale de la calculatrice`.

**Question B.1.** Les deux instances reçoivent **la même ligne** non substituée : `eureka.instance.instance-id=${spring.application.name}:${server.port}`. Le serveur ne remplace pas les `${...}`. Chaque instance la résout **dans son propre environnement** :
- `spring.application.name` vient de son `application.properties` **local** (`calcul-service`) ;
- `server.port` vient du fichier local (8081) pour la première instance, et de la **ligne de commande** (`--server.port=8083`) pour la seconde.

On obtient donc `calcul-service:8081` et `calcul-service:8083`, comme au TP4. Le tableau de bord Eureka plus bas le montre.

## Partie C : le serveur de configuration

`config-service` (port 9999) : `@EnableConfigServer` et `spring.cloud.config.server.git.uri=file:///C:/Users/kash_talel/microservices/TP5/calculatrice-config-repo`. Il s'inscrit dans Eureka sous **CONFIG-SERVICE**.

### C.5 : API REST `/{service}/{profil}[/{label}]`

| N° | URL (préfixe http://localhost:9999) | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `/calcul-service/default` | **200** | profiles `['default']`, label `null`, version `1b63a62` ; sources : `calcul-service.properties` → `application.properties` ; **calcul.max-operande = 1000** |
| 2 | `/calcul-service/dev` | **200** | profiles `['dev']`, label `null`, version `1b63a62` ; sources : `calcul-service-dev.properties` → `calcul-service.properties` → `application.properties` ; **calcul.max-operande = 100** |
| 3 | `/calcul-service/prod` | **200** | profiles `['prod']`, label `null`, version `1b63a62` ; sources : `calcul-service-prod.properties` → `calcul-service.properties` → `application.properties` ; **calcul.max-operande = 1000000** |
| 4 | `/historique-service/dev` | **200** | profiles `['dev']`, label `null`, version `1b63a62` ; sources : `historique-service-dev.properties` → `historique-service.properties` → `application.properties` ; **historique.max-operations = 3** |
| 5 | `/application/default` | **200** | profiles `['default']`, label `null`, version `1b63a62` ; sources : `application.properties` |
| 6 | `/inconnu-service/default` | **200** | profiles `['default']`, label `null`, version `1b63a62` ; sources : `application.properties` |
| 7 | `/calcul-service-dev.properties` | **200** | texte `.properties` fusionné : eureka.instance.instance-id: ${spring.application.name}:${server.port} ; eureka.instance.prefer-ip-address: true ; eureka.instance.lease-renewal-interval-in-se… |
| 8 | `/calcul-service/default/main` | **200** | profiles `['default']`, label `main`, version `1b63a62` ; sources : `calcul-service.properties` → `application.properties` ; **calcul.max-operande = 1000** |

![GET /calcul-service/dev](captures/02-c5-2-config-calcul-service-dev.png)

<details>
<summary><b>📸 Captures des 8 requêtes de C.5</b></summary>

![01-c5-1-config-calcul-service-default.png](captures/01-c5-1-config-calcul-service-default.png)

![02-c5-2-config-calcul-service-dev.png](captures/02-c5-2-config-calcul-service-dev.png)

![03-c5-3-config-calcul-service-prod.png](captures/03-c5-3-config-calcul-service-prod.png)

![04-c5-4-config-historique-service-dev.png](captures/04-c5-4-config-historique-service-dev.png)

![05-c5-5-config-application-default.png](captures/05-c5-5-config-application-default.png)

![06-c5-6-config-inconnu-service-default.png](captures/06-c5-6-config-inconnu-service-default.png)

![07-c5-7-config-calcul-service-dev-properties.png](captures/07-c5-7-config-calcul-service-dev-properties.png)

![08-c5-8-config-calcul-service-default-main.png](captures/08-c5-8-config-calcul-service-default-main.png)

</details>


**Question C.1.** Le client retient **100**. `propertySources` est ordonnée **du plus spécifique au plus général**, et le client s'arrête à la première source qui définit la propriété. `calcul-service-dev.properties` (service + profil, priorité 3 du tableau A.2) l'emporte donc sur `calcul-service.properties` (service, priorité 4). C'est aussi ce que montre la requête 7 (`calcul.max-operande=100` dans la vue fusionnée).

**Question C.2.** C'est les deux. *Avantage* : un nouveau service, ou un service sans configuration propre, reçoit quand même les propriétés communes sans erreur, et on peut ajouter son fichier plus tard. *Inconvénient* : une **faute de frappe** dans `spring.application.name` (par exemple `calcul-servce`) passe **inaperçue** côté serveur. Le service reçoit seulement `application.properties` et démarre avec une configuration incomplète. Ici, il planterait sur `calcul.max-operande` introuvable, ce qui est un moindre mal. Une propriété optionnelle (`${x:defaut}`) masquerait l'erreur complètement. La 404 aurait l'avantage de signaler l'erreur tout de suite.

## Partie D : les clients

### D.4 : calcul-service client du serveur de configuration

Les cinq lignes Eureka/LoadBalancer/forward-headers ont été **retirées** du fichier local de `calcul-service` : elles viennent du dépôt. La console au démarrage :

```
INFO Fetching config from server at : http://localhost:9999
INFO Located environment: name=calcul-service, profiles=[default], label=null, version=1b63a624aff50277a799bf69e16a43314d392d7a, state=
INFO Tomcat started on port 8081 (http) with context path '/'
INFO DiscoveryClient_CALCUL-SERVICE/calcul-service:8081 - registration status: 204
```

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /calcul/config` | **200** | `{ "service": "calcul-service", "port": 8081, "profil": "default", "maxOperande": 1000, "message": "Configuration par defaut (profil default)", "equipe": "Equipe Calculatrice - FSS" }` |
| 2 | `GET /calcul/somme` a=2, b=3 | **200** | `5` |
| 3 | `GET /calcul/somme` a=5000, b=1 | **400** | `Erreur : operande hors limite (max 1000)` |
| 4 | `GET /calcul/produit` a=1000, b=1000 | **200** | `1000000` (limite **inclusive**) |
| 5 | `/actuator/env/calcul.max-operande` | **200** | `calcul-service.properties = 1000` |
| 6 | `/actuator/env/eureka.instance.prefer-ip-address` | **200** | `application.properties = true` |

Traces de l'instance 8081 pendant ces requêtes : `[calcul-service:8081] somme 2+3 ; [calcul-service:8081] produit 1000*1000`. La requête 3 n'a **aucune** trace : la limite est vérifiée avant.

![D.4 requête 1](captures/09-d4-1-config-8081.png)

<details>
<summary><b>📸 Captures D.4 (requêtes 2 à 6)</b></summary>

![10-d4-2-somme-2-3.png](captures/10-d4-2-somme-2-3.png)

![11-d4-3-somme-5000-1.png](captures/11-d4-3-somme-5000-1.png)

![12-d4-4-produit-1000-1000.png](captures/12-d4-4-produit-1000-1000.png)

![13-d4-5-env-calcul-max-operande.png](captures/13-d4-5-env-calcul-max-operande.png)

![14-d4-6-env-eureka-prefer-ip.png](captures/14-d4-6-env-eureka-prefer-ip.png)

</details>


Seconde instance (8083) : `GET /calcul/config` donne `{ "service": "calcul-service", "port": 8083, "profil": "default", "maxOperande": 1000, "message": "Configuration par defaut (profil default)", "equipe": "Equipe Calculatrice - FSS" }`. C'est la même configuration, au port près (priorité 1 : la ligne de commande).

<details>
<summary><b>📸 Capture : configuration de l'instance 8083</b></summary>

![15-d4-config-8083.png](captures/15-d4-config-8083.png)

</details>


**Question D.1.** Requêtes faites :
- `/actuator/env/server.port` : `Config resource 'class path resource [application.properties]' via location 'optional:classpath:/' = 8081`. La valeur vient du fichier **local** (`application.properties` du `.jar`). Pour l'instance 8083, elle viendrait de `commandLineArgs`.
- `/actuator/env/spring.application.name` : `Config resource 'class path resource [application.properties]' via location 'optional:classpath:/' = calcul-service`. Elle vient aussi du fichier local, et ne **peut** pas venir du dépôt, puisque c'est le nom envoyé au serveur.

<details>
<summary><b>📸 Captures question D.1</b></summary>

![16-d1-env-server.port.png](captures/16-d1-env-server.port.png)

![17-d1-env-spring.application.name.png](captures/17-d1-env-spring.application.name.png)

</details>


**Question D.2 : expérience, config-service arrêté.**

*Avec `optional:`*, le démarrage commence sans erreur de connexion bloquante. Il échoue ensuite **à la création des beans**, sur le `@Value` sans valeur par défaut :

```
WARN Could not locate PropertySource ([ConfigServerConfigDataResource uris = array<String>['http://localhost:9999'], optional = true, profiles = 'default']): I/O error on GET request for "http://localhost:9999/calcul-service/default": Conne
INFO Tomcat started on port 8081 (http) with context path '/'
WARN Exception encountered during context initialization - cancelling refresh attempt: org.springframework.beans.factory.BeanCreationException: Error creating bean with name 'scopedTarget.calculController': Injection of autowired dependenci
org.springframework.beans.factory.BeanCreationException: Error creating bean with name 'scopedTarget.calculController': Injection of autowired dependencies failed
Caused by: org.springframework.util.PlaceholderResolutionException: Could not resolve placeholder 'calcul.max-operande' in value "${calcul.max-operande}"
```

*Sans `optional:`* (`--spring.config.import=configserver:http://localhost:9999`), l'échec arrive **plus tôt**, dès la préparation de l'environnement, avant toute création de bean. Le message nomme directement le serveur de configuration :

```
14:27:31.532 [main] ERROR org.springframework.boot.SpringApplication -- Application run failed
org.springframework.cloud.config.client.ConfigClientFailFastException: Could not locate PropertySource and the resource is not optional, failing
Caused by: org.springframework.web.client.ResourceAccessException: I/O error on GET request for "http://localhost:9999/application/default": Connection refused: getsockopt
Caused by: java.net.ConnectException: Connection refused: getsockopt
```

Le second message est **plus clair** : il dit tout de suite que le serveur de configuration est injoignable, alors que le premier parle d'une propriété manquante et oblige à remonter la cause. **Conclusion** : un microservice qui lit une configuration indispensable dépend de son serveur de configuration **au démarrage** (pas pendant le fonctionnement). Ce serveur devient un composant critique, à rendre hautement disponible (plusieurs instances, dépôt Git distant). Sinon, il faut prévoir des valeurs de repli locales. `optional:` + `${x:defaut}` permet un démarrage dégradé.

### D.5 : historique-service et `@ConfigurationProperties`

`HistoriqueParams` (`@ConfigurationProperties(prefix = "historique")`, getters et setters Lombok), enregistré par `@EnableConfigurationProperties(HistoriqueParams.class)`. `OperationController` reçoit `params` par le constructeur `@RequiredArgsConstructor` du TP4 (rien à écrire) et répond **409** quand l'historique est plein.

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /operations/config` | **200** | `{ "service": "historique-service", "port": 8082, "profil": "default", "maxOperations": 50, "message": "Configuration pa…` |
| 2 | `POST /operations` `{{"operateur":"somme","a":8,"b":2}}` | **201** | `{ "id": 1, "operateur": "somme", "a": 8, "b": 2, "resultat": 10 }` |
| 3 | `POST /operations` `{{"operateur":"produit","a":5000,"b":2}}` | **400** | `{ "erreur": "Erreur : operande hors limite (max 1000)" }` |
| 4 | `POST /operations` `{{"operateur":"division","a":7,"b":0}}` | **400** | `{ "erreur": "Erreur : division par 0 impossible" }` |
| 5 | `GET /operations` | **200** | `[ { "id": 1, "operateur": "somme", "a": 8, "b": 2, "resultat": 10 } ]` |

La requête 3 montre une propriété du dépôt (`calcul.max-operande`) qui agit sur toute une chaîne d'appels : `historique-service` → OpenFeign → `calcul-service` répond 400, et le message est relayé par `catch (FeignException.BadRequest)`. `historique-service` ne connaît pas cette propriété.

<details>
<summary><b>📸 Captures D.5</b></summary>

![18-d5-1-config.png](captures/18-d5-1-config.png)

![19-d5-2-post-somme.png](captures/19-d5-2-post-somme.png)

![20-d5-3-post-produit-5000.png](captures/20-d5-3-post-produit-5000.png)

![21-d5-4-post-division-0.png](captures/21-d5-4-post-division-0.png)

![22-d5-5-get-operations.png](captures/22-d5-5-get-operations.png)

</details>


### D.6 : à travers la passerelle

![Eureka : quatre services](captures/23-d6-eureka-quatre-services.png)

| N° | Requête (préfixe http://localhost:8888) | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /calcul-service/calcul/config` (×4) | **200** | ports successifs : **8081 → 8083 → 8081 → 8083** ; `maxOperande` = 1000, 1000, 1000, 1000 |
| 2 | `GET /historique-service/operations/config` | **200** | `{ "service": "historique-service", "port": 8082, "profil": "default", "maxOperations": 50, "message": "Configuration par defaut (profil default)", "equipe": "E…` |
| 3 | `GET /config-service/calcul-service/default` | **200** | la réponse de C.5, requête 1 (sources : `calcul-service.properties`, `application.properties`) |
| 4 | `GET /actuator/gateway/routes` | **200** | routes : `ReactiveCompositeDiscoveryClient_CALCUL-SERVICE`, `ReactiveCompositeDiscoveryClient_GATEWAY-SERVICE`, `ReactiveCompositeDiscoveryClient_HISTORIQUE-SERVICE`, `ReactiveCompositeDiscoveryClient_CONFIG-SERVICE` |

<details>
<summary><b>📸 Captures D.6</b></summary>

![24-d6-1-gateway-calcul-config-x4.png](captures/24-d6-1-gateway-calcul-config-x4.png)

![25-d6-2-gateway-historique-config.png](captures/25-d6-2-gateway-historique-config.png)

![26-d6-3-gateway-config-service.png](captures/26-d6-3-gateway-config-service.png)

![27-d6-4-gateway-routes.png](captures/27-d6-4-gateway-routes.png)

</details>


**Question D.3. Protéger la configuration.**
1. **Ne pas exposer le serveur par la passerelle.** Exclure `CONFIG-SERVICE` des routes dynamiques (`discovery.locator.include-expression: serviceId != 'CONFIG-SERVICE'`) ou repasser en routes statiques, et n'ouvrir le port 9999 qu'au réseau interne. Ajouter aussi une **authentification** sur le serveur (Spring Security, *basic auth* : `spring.cloud.config.username/password` côté client).
2. **Chiffrer les valeurs sensibles** dans le dépôt : `password={cipher}AQB…` (points `/encrypt` et `/decrypt`, clé symétrique `encrypt.key` ou paire RSA). Le secret n'est alors jamais en clair dans Git. On peut aussi sortir complètement les secrets du dépôt, avec un backend **Vault**.

## Partie E : modifier la configuration sans redémarrer

### E.1 : commit dans le dépôt, le client n'est pas prévenu

`calcul.max-operande=2000`, puis `git commit -m "Limite de calcul-service relevee a 2000"`.

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET :9999/calcul-service/default` | **200** | `calcul.max-operande` = **2000**, version `fbbb049` (le nouveau commit) |
| 2 | `GET /calcul/config` (8081) | **200** | `maxOperande` = **1000** : pas encore relu |
| 3 | `GET /calcul/somme` a=1500, b=1 (8081) | **400** | `Erreur : operande hors limite (max 1000)` |

<details>
<summary><b>📸 Captures E.1</b></summary>

![28-e1-1-config-server-2000.png](captures/28-e1-1-config-server-2000.png)

![29-e1-2-config-8081-avant-refresh.png](captures/29-e1-2-config-8081-avant-refresh.png)

![30-e1-3-somme-1500-avant-refresh.png](captures/30-e1-3-somme-1500-avant-refresh.png)

</details>


### E.2 : `POST /actuator/refresh`

Réponse du refresh sur 8081 :

![POST /actuator/refresh](captures/31-e2-refresh-8081.png)

| Requête | Statut | Réponse obtenue |
|---|---|---|
| `POST /actuator/refresh` (8081) | **200** | `[ "config.client.version", "calcul.message", "calcul.max-operande" ]` |
| `GET /calcul/config` (8081) | **200** | `{ "service": "calcul-service", "port": 8081, "profil": "default", "maxOperande": 2000, "message": "Limite relevee a 2000 (modification E.1)", "equipe": "Equipe Calculatr…` |
| `GET /calcul/somme` 1500+1 (8081) | **200** | `1501` |
| `GET /calcul/somme` 1500+1 (**8083**, pas rafraîchie) | **400** | `Erreur : operande hors limite (max 1000)` |
| `POST /actuator/refresh` (8083) | **200** | `[ "config.client.version", "calcul.message", "calcul.max-operande" ]` |
| `GET /calcul/somme` 1500+1 (8083 après refresh) | **200** | `1501` |

`GET /calcul/config` **avant** et **après** le refresh (8081) :

![Avant refresh](captures/29-e1-2-config-8081-avant-refresh.png)

![Après refresh](captures/32-e2-config-8081-apres-refresh.png)

<details>
<summary><b>📸 Autres captures E.2</b></summary>

![33-e2-somme-1500-apres-refresh.png](captures/33-e2-somme-1500-apres-refresh.png)

![34-e2-somme-1500-instance-8083.png](captures/34-e2-somme-1500-instance-8083.png)

![35-e2-refresh-8083.png](captures/35-e2-refresh-8083.png)

![36-e2-somme-1500-8083-apres.png](captures/36-e2-somme-1500-8083-apres.png)

</details>


**Question E.1.** Le serveur de configuration ne garde **rien en mémoire** entre deux requêtes : il relit le dépôt à chaque `GET /{service}/{profil}`, ce qu'a montré la requête E.1-1. C'est le **client** qui a lu sa configuration une seule fois, au démarrage, et la garde dans son environnement et ses beans. C'est donc à lui qu'il faut demander de la relire.

### E.3 : `@ConfigurationProperties` contre `@Value`

Commit : `historique.max-operations=2` et `calculatrice.equipe=… (modification E.3)`. `POST /actuator/refresh` sur 8082 renvoie `[ "config.client.version", "historique.max-operations", "historique.message", "calculatrice.equipe" ]`.

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /operations/config` | **200** | `{ "service": "historique-service", "port": 8082, "profil": "default", "maxOperations": 2, "message": "Limite abaissee a…` |
| 2 | `POST /operations` `{{"operateur":"somme","a":1,"b":1}}` | **201** | `{ "id": 2, "operateur": "somme", "a": 1, "b": 1, "resultat": 2 }` |
| 3 | `POST /operations` `{{"operateur":"somme","a":2,"b":2}}` | **409** | `{ "erreur": "Historique plein : 2 operations au maximum" }` |
| 4 | `DELETE /operations/1` | **204** | vide |
| 5 | `POST /operations` `{{"operateur":"somme","a":2,"b":2}}` | **201** | `{ "id": 3, "operateur": "somme", "a": 2, "b": 2, "resultat": 4 }` |

À la requête 1, `maxOperations` vaut **2** et le message est le nouveau : le bean `@ConfigurationProperties` a été re-rempli. Mais `equipe` vaut encore **« Equipe Calculatrice - FSS »** : c'est un `@Value` dans un bean **sans** `@RefreshScope`, il n'est pas relu.

Après un refresh de chaque instance de `calcul-service`, `GET /calcul/config` donne `equipe` = **« Equipe Calculatrice - FSS (modification E.3) »** (8081) et **« Equipe Calculatrice - FSS (modification E.3) »** (8083). Il est bien mis à jour, parce que `ConfigController` est `@RefreshScope`.

![E.3 requête 1](captures/38-e3-1-config.png)

<details>
<summary><b>📸 Captures E.3</b></summary>

![39-e3-2-post-somme-1-1.png](captures/39-e3-2-post-somme-1-1.png)

![40-e3-3-post-somme-2-2-plein.png](captures/40-e3-3-post-somme-2-2-plein.png)

![41-e3-4-delete-1.png](captures/41-e3-4-delete-1.png)

![42-e3-5-post-somme-2-2.png](captures/42-e3-5-post-somme-2-2.png)

![37-e3-refresh-8082.png](captures/37-e3-refresh-8082.png)

![43-e3-config-8081-equipe.png](captures/43-e3-config-8081-equipe.png)

![44-e3-config-8083-equipe.png](captures/44-e3-config-8083-equipe.png)

</details>


**Question E.2.**

| Lecture de la propriété | Relue après `/actuator/refresh` ? |
|---|---|
| `@Value` dans un bean `@RefreshScope` | **Oui** : le bean est détruit et recréé au prochain appel, ses `@Value` sont réévalués |
| `@Value` dans un bean ordinaire (singleton) | **Non** : la valeur injectée au démarrage reste jusqu'au redémarrage |
| Attribut d'un bean `@ConfigurationProperties` | **Oui** : le bean est re-lié (setters rappelés) sur le même objet, sans `@RefreshScope` |

**Règle de conception** : regrouper toute la configuration modifiable à chaud dans des classes `@ConfigurationProperties` (avec setters), ou la lire dans des beans `@RefreshScope`. Il ne faut jamais lire une propriété « à chaud » par `@Value` dans un singleton ordinaire. Les autres beans lisent ensuite ces valeurs **à chaque utilisation**, sans en faire une copie.

**Question E.3 : expérience, modification non validée.** `calcul.message` a été modifié sans commit (`git status --short` : `M calcul-service.properties`).

| | Valeur servie par `:9999/calcul-service/default` | `version` | `GET /calcul/config` (8081) après refresh |
|---|---|---|---|
| Avant le commit | « Modification non validee (question E.3) » | `cbbd8b5` | `message` = « Modification non validee (question E.3) » ; refresh : `["calcul.message"]` |
| Après le commit | « Modification non validee (question E.3) » | `96cebf6` | `message` = « Modification non validee (question E.3) » ; refresh : `["config.client.version"]` |

<details>
<summary><b>📸 Captures question E.3</b></summary>

![45-qe3-serveur-avant-commit.png](captures/45-qe3-serveur-avant-commit.png)

![46-qe3-serveur-apres-commit.png](captures/46-qe3-serveur-apres-commit.png)

</details>


**Conclusion : ce n'est pas ce que je pensais.** J'attendais que le serveur ne serve que l'état validé. L'expérience montre le contraire avec un dépôt local `file:///`. Spring Cloud Config **n'en fait pas de clone** : il lit directement la **copie de travail**. Il a donc servi la modification **non validée** (ligne « Avant le commit »), et le refresh de 8081 l'a appliquée (`["calcul.message"]`). Pire, la réponse annonçait toujours `version` = `cbbd8b5`, l'identifiant du **dernier commit**, alors que le contenu servi n'était pas celui de ce commit. Après le commit, seule la `version` change (`96cebf6`), et le refresh ne signale plus que `config.client.version`.

On en tire trois leçons :
1. Avec un dépôt local, un brouillon en cours d'édition peut partir en production au prochain refresh. `version` ne permet alors plus de savoir ce qui est réellement servi, et l'historique Git ne contient pas la configuration appliquée.
2. Le commit garde son rôle de traçabilité et d'annulation (`git revert`), mais **il ne protège pas** contre une modification non validée quand le serveur lit le même dossier.
3. En production, on fait pointer le serveur vers un dépôt **distant** (`https://…` ou `ssh://…`). Le serveur le **clone** dans un dossier temporaire et le met à jour par *fetch*. Il ne voit alors que ce qui a été validé **et poussé** (`git push`), et `version` correspond exactement au contenu servi. Le dépôt `file:///` est une facilité de TP.

## Partie F : profils dev et prod

### F.1 : instance 8081 en `dev`

```
INFO The following 1 profile is active: "dev"
INFO Located environment: name=calcul-service, profiles=[default], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
INFO Located environment: name=calcul-service, profiles=[dev], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
```

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /calcul/config` | **200** | `{ "service": "calcul-service", "port": 8081, "profil": "dev", "maxOperande": 100, "message": "Profil dev : operandes limites a 100", "equipe": "Equipe Calculatrice - FSS…` |
| 2 | `GET /calcul/somme` a=150, b=1 | **400** | `Erreur : operande hors limite (max 100)` |
| 3 | `GET /calcul/somme` a=99, b=1 | **200** | `100` |
| 4 | `/actuator/env/calcul.max-operande` | **200** | `calcul-service-dev.properties = 100`; `calcul-service.properties = 2000` (la première l'emporte) |

<details>
<summary><b>📸 Captures F.1</b></summary>

![47-f1-1-config-dev.png](captures/47-f1-1-config-dev.png)

![48-f1-2-somme-150-1.png](captures/48-f1-2-somme-150-1.png)

![49-f1-3-somme-99-1.png](captures/49-f1-3-somme-99-1.png)

![50-f1-4-env-max-operande-dev.png](captures/50-f1-4-env-max-operande-dev.png)

</details>


### F.2 : instance 8083 en `prod`, à travers la passerelle

```
INFO The following 1 profile is active: "prod"
INFO Located environment: name=calcul-service, profiles=[default], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
INFO Located environment: name=calcul-service, profiles=[prod], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
```

Instance 8083 seule : `{ "service": "calcul-service", "port": 8083, "profil": "prod", "maxOperande": 1000000, "message": "Profil prod : operandes limites a 1 000 000", "equipe": "Equipe Calcul…`.

**Deux réponses consécutives** de `GET :8888/calcul-service/calcul/config` (Swagger UI de la passerelle, deux clics sur *Execute*) :


![52-f2-1-gateway-config-clic-1.png](captures/52-f2-1-gateway-config-clic-1.png)

![53-f2-1-gateway-config-clic-2.png](captures/53-f2-1-gateway-config-clic-2.png)


| N° | Requête (préfixe http://localhost:8888/calcul-service) | Réponses obtenues (six exécutions) |
|---|---|---|
| 1 | `GET /calcul/config` | 8083/prod/max 1000000 → 8081/dev/max 100 → 8083/prod/max 1000000 → 8081/dev/max 100 → 8083/prod/max 1000000 → 8081/dev/max 100 |
| 2 | `GET /calcul/somme` a=500, b=1 | 200 (501) → 400 (Erreur : operande hors limite (max 100)) → 200 (501) → 400 (Erreur : operande hors limite (max 100)) → 400 (Erreur : operande hors limite (max 100)) → 200 (501) |

<details>
<summary><b>📸 Capture du 6e envoi de la requête 2</b></summary>

![54-f2-2-gateway-somme-500-x6.png](captures/54-f2-2-gateway-somme-500-x6.png)

</details>


La requête 2 montre ce qu'il **ne faut pas faire** : derrière un même nom de service et un même répartiteur, la même requête est tantôt acceptée, tantôt refusée. Les profils servent à distinguer des **environnements**, pas des instances d'un même environnement.

### F.3 : historique-service en `dev`

```
INFO The following 1 profile is active: "dev"
INFO Located environment: name=historique-service, profiles=[default], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
INFO Located environment: name=historique-service, profiles=[dev], label=null, version=96cebf6b858b91fed1e000c38857e7c6d8a638e8, state=
```

| N° | Requête | Statut | Réponse obtenue |
|---|---|---|---|
| 1 | `GET /operations/config` | **200** | `{ "service": "historique-service", "port": 8082, "profil": "dev", "maxOperations": 3, "message": "Profil dev : 3 operations au maximum", "equipe": "Equipe Calculatrice -…` |
| 2 à 4 | `POST /operations` `{"operateur":"somme","a":1,"b":1}` ×3 | **201 / 201 / 201** | ids 1, 2, 3 |
| 5 | `POST /operations` (4e) | **409** | `{ "erreur": "Historique plein : 3 operations au maximum" }` |
| 6 | `GET :9999/historique-service/dev` | **200** | `historique-service-dev.properties` : historique.max-operations = 3 ; `historique-service.properties` : historique.max-operations = 2 ; `application.properties` : historique.max-operations = — |

<details>
<summary><b>📸 Captures F.3</b></summary>

![55-f3-1-config-dev.png](captures/55-f3-1-config-dev.png)

![56-f3-4-post.png](captures/56-f3-4-post.png)

![57-f3-5-post-409.png](captures/57-f3-5-post-409.png)

![58-f3-6-config-server-historique-dev.png](captures/58-f3-6-config-server-historique-dev.png)

</details>


État final, laissé comme demandé : 8081 en `dev`, 8083 en `prod`, `historique-service` en `dev`.

![Eureka final](captures/59-eureka-final.png)

**Question F.1.** L'instance `prod` reçoit **trois** sources : `calcul-service-prod.properties` (les deux lignes `calcul.*`), puis `calcul-service.properties`, puis `application.properties`. `calculatrice.equipe` et les réglages `eureka.instance.*` viennent de `application.properties` du dépôt, commun à tous. Il ne fallait **pas** les recopier : un fichier de profil ne contient que ce qui **diffère** du cas général. Les recopier ferait réapparaître le problème n°1 du TP (la duplication).

**Question F.2.** Il faut créer `application-prod.properties` dans le dépôt, puis le valider par un commit :

```properties
eureka.instance.lease-renewal-interval-in-seconds=30
eureka.instance.lease-expiration-duration-in-seconds=90
```

Le serveur sert `application-{profil}.properties` à **tous** les services lancés dans ce profil, avec une priorité supérieure à `application.properties`. Les autres profils ne sont pas touchés. On pourrait aussi simplement *supprimer* ces deux lignes de `application.properties` pour revenir aux valeurs par défaut, mais cela changerait **tous** les profils.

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
      -> JSON {version: <commit>, propertySources:[dev, service, commun]}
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
- `spring.application.name` est le `{service}` de la requête au serveur : il faut le connaître **avant** de l'interroger.
- `spring.config.import` est l'**adresse** du serveur : on ne peut pas la demander au serveur.
- `server.port` : les instances d'un même service partagent le même nom, donc le même fichier du dépôt, mais ont chacune leur port. On le fixe localement ou en ligne de commande. Dans le dépôt, il imposerait le même port à toutes les instances.

**4. `optional:`.** *Avantage* : le microservice peut démarrer même si le serveur de configuration est arrêté, s'il a des valeurs de repli. Cela évite une dépendance dure au démarrage, ce qui est pratique en développement. *Inconvénient* : en cas de panne, il démarre avec une configuration **incomplète ou différente** de celle attendue. Au mieux, il échoue plus loin avec un message trompeur (`Could not resolve placeholder`), comme vu en D.2. Au pire, il tourne silencieusement avec de mauvaises valeurs. **En production**, je retirerais `optional:` (comportement *fail fast*), avec `spring.cloud.config.retry` pour tolérer un serveur qui démarre un peu plus tard. Il vaut mieux qu'une instance refuse de démarrer plutôt qu'elle serve avec une mauvaise configuration.

**5. Spring Cloud Bus.** Il relie toutes les instances par un **courtier de messages** (*message broker*) : **RabbitMQ** ou **Kafka** (`spring-cloud-starter-bus-amqp` / `-kafka`). On envoie un seul `POST /actuator/**busrefresh**` (qui remplace `/actuator/refresh`) à n'importe quelle instance, ou au serveur. Un événement `RefreshRemoteApplicationEvent` est alors publié sur le bus, et **toutes** les instances abonnées se rafraîchissent. Avec `spring-cloud-config-monitor`, un *webhook* Git (push sur GitHub) peut même déclencher ce rafraîchissement automatiquement.

**6. `@Value` + `@RefreshScope` contre `@ConfigurationProperties`.**

| | `@Value` + `@RefreshScope` | `@ConfigurationProperties` |
|---|---|---|
| Écriture | une annotation par propriété, nom en chaîne `${...}` répété | une classe par préfixe, attributs typés, relaxed binding (`max-operations` → `maxOperations`) |
| Conversion de types | simple (int, String…), par champ | complète : listes, maps, durées (`5s`), objets imbriqués, validation `@Validated` |
| Absence de la propriété | échec au démarrage (sauf `${x:defaut}`) | valeur par défaut Java, pas d'échec |
| Au refresh | le bean entier est **recréé** (proxy) au prochain appel | le **même** objet est re-lié (setters) |
| Préférable quand… | une ou deux valeurs isolées, dans un contrôleur | un groupe cohérent de réglages, réutilisé par plusieurs beans |

**7. Chiffrement.** Dans le dépôt, on écrit `cle={cipher}AQB9f…`. La valeur chiffrée s'obtient par `POST /encrypt` sur le serveur. La **clé** est détenue par le **serveur de configuration** : clé symétrique `encrypt.key`, ou paire RSA dans un *keystore* (`encrypt.key-store.*`). Elle n'est jamais dans le dépôt. Par défaut, la valeur est **déchiffrée par le serveur au moment où il répond** : le client reçoit la valeur en clair, d'où l'importance de protéger le transport (HTTPS) et l'accès au serveur. Avec `spring.cloud.config.server.encrypt.enabled=false`, le serveur renvoie la valeur chiffrée et c'est le **client**, qui possède alors la clé, qui la déchiffre.

**8. Passerelle et annuaire clients du serveur de configuration.** Pour la passerelle :
1. ajouter `spring-cloud-starter-config` (et Actuator, déjà présent) au `pom.xml` ;
2. dans son `application.yml` local, ne garder que `spring.application.name`, `server.port`, `spring.config.import: optional:configserver:http://localhost:9999` et `eureka.client.service-url.defaultZone` ;
3. créer `gateway-service.yml` (ou `.properties`) dans le dépôt avec les routes, le *discovery locator*, `springdoc.*`, `management.*`, `trusted-proxies`. Les réglages Eureka et LoadBalancer viennent déjà de `application.properties` du dépôt.

On y gagnerait la **suppression de la dernière duplication** (réglages Eureka) et des routes **modifiables à chaud** : Spring Cloud Gateway recharge ses routes sur un `RefreshRoutesEvent`, déclenché par `/actuator/refresh`. On pourrait aussi avoir des routes différentes par profil. L'**annuaire** pourrait techniquement être client lui aussi, à condition que le serveur de configuration démarre avant lui et n'ait pas besoin de lui pour être trouvé. C'est déconseillé : cela crée une dépendance circulaire au démarrage (config-service s'inscrit dans Eureka), alors que l'annuaire, avec 5 propriétés stables, n'y gagne presque rien.

**9. Revenir en arrière.** Côté dépôt, `git log --oneline` permet de repérer le commit fautif, puis `git revert <id>` crée un **nouveau** commit qui annule la modification (l'historique est conservé). Côté microservices, il suffit d'**un `POST /actuator/refresh` par instance concernée** (ou un seul `busrefresh` avec Spring Cloud Bus), sans recompilation ni redémarrage. `config.client.version` dans la réponse du refresh, comme `version` côté serveur, permet de vérifier que chaque instance sert bien le commit attendu. Avec les 2 instances de ce TP, cela fait **1 commande Git + 2 refresh**.

**10. Mode `native`.** On perd tout ce que Git apporte : l'**historique** (qui, quand, quoi), la `version` servie (pas d'identifiant de commit), le **retour arrière** (`git revert`), les **labels** (branches et tags par environnement ou version, le 3e segment de l'URL), la revue de code (*pull requests*) et la réplication facile vers un dépôt distant. Le mode natif suffit pour le **développement local**, les tests automatisés ou une démonstration : un seul développeur, une configuration jetable, aucune exigence de traçabilité. Il convient aussi quand les fichiers sont déjà gérés par un autre outil, par exemple montés par Kubernetes (ConfigMap).

**11.** Voir « Construire et lancer sans IntelliJ » en tête de ce document.
