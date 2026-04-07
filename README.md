# Application Python (Docker) — session VISA série via **PyVISA-proxy**

Conteneur **Debian 13 (Trixie)** avec **PyVISA**, **PyVISA-py** et **PyVISA-proxy** (côté client). **Aucun NI-VISA / pilote `.deb` dans l’image.**

Le port COM est attaché **sur Windows** (NI-VISA ou PyVISA-py en local). Un **serveur PyVISA-proxy** sur cette machine expose les ressources (ex. `ASRL1::INSTR`) sur le réseau ; le conteneur s’y connecte avec `PYVISA_PROXY=hôte:port`.

Les chaînes **`visa://machine/ASRL1::INSTR`** (NI-VISA Server distant) **ne sont pas** utilisées depuis Linux avec cette architecture : le client parle au **proxy**, pas au protocole NI `visa://`.

## Prérequis côté Windows

1. **Python** avec `pip install pyvisa pyvisa-proxy` (et le backend qui ouvre réellement le COM : en général **NI-VISA Runtime** installé sur la même machine, ou PyVISA-py + port série accessible).
2. La ressource série (ex. `ASRL1::INSTR` pour COM1) visible dans **NI MAX** ou via `list_resources()` en local.
3. Démarrer le serveur proxy (port à ouvrir au pare-feu Windows), par exemple :

   ```text
   pyvisa_proxy --port 5000
   ```

   Avec port RPC différent :

   ```text
   pyvisa_proxy --port 5000 --rpc-port 5001
   ```

   Si le serveur utilise PyVISA-py au lieu de NI-VISA sur Windows :

   ```text
   pyvisa_proxy --port 5000 --backend "@py"
   ```

   Documentation : [PyVISA-proxy — serveur](https://pyvisa-proxy.readthedocs.io/en/stable/server.html).

4. **Pare-feu** : autoriser le trafic TCP entrant sur le **port de synchronisation** (ex. `5000`) et, si utilisé, le **`--rpc-port`** depuis le sous-réseau où tournent les conteneurs.

## Construction de l’image (sans .deb NI)

Plus besoin de copier `ni-visa*.deb` dans le dépôt.

```bash
docker compose build
```

## Exécution

Variables utiles (voir [`docker-compose.yml`](docker-compose.yml)) :

| Variable | Rôle |
|----------|------|
| `PYVISA_PROXY` | `hôte:port` du serveur sur Windows (défaut compose : `host.docker.internal:5000`) |
| `VISA_RESOURCE` | Ressource par défaut si l’argument est omis (ex. `ASRL1::INSTR`) |
| `VISA_TIMEOUT_MS` | Timeout en ms (défaut `10000`) |
| `PYVISA_LIBRARY` | Rare : autre backend PyVISA si vous n’utilisez pas le proxy |

Affichage de l’aide :

```bash
docker compose run --rm app
```

### Sous-commande `open`

Ouvre la session jusqu’à **Ctrl+C** ou arrêt du conteneur ; fermeture propre dans un `finally`.

```bash
docker compose run --rm -it app open "ASRL1::INSTR"
```

Si le proxy n’est pas sur l’hôte Docker par défaut :

```bash
set PYVISA_PROXY=192.168.1.10:5000
docker compose run --rm -it app open "ASRL1::INSTR"
```

### Sous-commande `close`

Cycle court : ouverture puis fermeture immédiate.

```bash
docker compose run --rm app close "ASRL1::INSTR"
```

### Exemple avec `VISA_RESOURCE`

```bash
set VISA_RESOURCE=ASRL1::INSTR
docker compose run --rm -it app open
```

Sous Linux/macOS : `export VISA_RESOURCE=...`

## Mode sans proxy (`@py` uniquement)

Si **`PYVISA_PROXY`** est vide **et** **`PYVISA_LIBRARY`** non utilisé, le script utilise le backend **`@py`**. C’est adapté à une ressource accessible en **TCP brut** depuis le conteneur, par exemple **`TCPIP::hôte::port::SOCKET`**, pas à un COM Windows sans pont réseau.

## Développement local hors Docker (optionnel)

```bash
python3 -m venv .venv
# Windows : .venv\Scripts\activate
pip install -r requirements.txt
set PYVISA_PROXY=127.0.0.1:5000
python visa_serial_session.py close ASRL1::INSTR
```

## Limites

- **`close`** en un second `docker compose run` ne ferme pas le handle d’une session **`open`** encore active dans un autre processus ; c’est un cycle ouverture / fermeture local à cette invocation.
- Baud rate et autres attributs série se règlent comme en PyVISA **local**, côté code qui manipule la ressource ; le proxy relaie en principe ces réglages vers la session Windows (selon version PyVISA-proxy).
- **NI-VISA Server** (`visa://...`) côté client Linux n’est pas requis ni supporté par ce dépôt : architecture **PyVISA-proxy** uniquement.
