# Dune Imperium — Timer

Timer de partie pour **Dune Imperium** en mode deux équipes, avec interface graphique Tkinter.

## Fonctionnalités

- **Temps personnel par tour** : chaque joueur dispose d'un temps individuel pour jouer son tour (90s par défaut).
- **Temps d'équipe partagé** : quand le temps personnel est écoulé, le temps d'équipe prend le relais automatiquement.
- **Gestion des manches** : à chaque nouvelle manche, du temps d'équipe est ajouté avec conservation partielle configurable.
- **2 équipes de 3 joueurs** : noms personnalisables depuis l'écran de configuration.
- **Alertes sonores** : bips à l'expiration du temps personnel et du temps d'équipe.
- **Interface thématique** : palette de couleurs or/bleu inspirée de l'univers Dune.

## Prérequis

- Python 3.10+
- Tkinter (inclus avec la plupart des installations Python)

## Lancement

```bash
python dune_timer.py
```

## Configuration

L'écran d'accueil permet de régler :

| Paramètre | Défaut | Description |
|---|---|---|
| Temps personnel / tour | 90 s | Durée individuelle avant de puiser dans le temps d'équipe |
| Temps d'équipe / manche | 120 s | Temps ajouté à la réserve d'équipe à chaque manche |
| Temps conservé / manche | 50 % | Pourcentage du temps d'équipe restant conservé entre les manches |

## Utilisation

1. Configurer les noms des joueurs et les durées, puis cliquer sur **Démarrer la partie**.
2. Cliquer sur le nom d'un joueur pour lancer son timer personnel.
3. À l'expiration du temps personnel, le temps d'équipe se déclenche automatiquement.
4. Cliquer sur **Fin de tour** pour arrêter le timer, ou **Nouveau timer (même équipe)** pour enchaîner.
5. Cliquer sur **+ Nouvelle manche** entre les manches pour recharger le temps d'équipe.
