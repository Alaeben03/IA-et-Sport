# IA et Sport : Analyse de Trajectoires en Handball

Ce projet utilise l'Intelligence Artificielle et la géométrie algorithmique pour analyser les déplacements et les comportements des joueurs de handball à partir de données de positionnement.

## Fonctionnalités
* **Traitement de données** : Nettoyage et préparation des coordonnées des joueurs et du ballon.
* **Analyse spatiale** : Génération de diagrammes de Voronoi et triangulation de Delaunay pour analyser l'occupation du terrain.
* **Visualisation** : Affichage dynamique des trajectoires sur un terrain de handball modélisé en Python.
* **Détection d'événements** : Analyse des écrans (Block/Screen) et des phases de jeu spécifiques.

## Structure du Code
* `Main.py` : Point d'entrée principal de l'application.
* `Trajectories.py` : Gestion et calcul des déplacements.
* `Vor_Del.py` : Algorithmes de partitionnement spatial (Voronoi/Delaunay).
* `pitch.py` : Modélisation graphique du terrain de sport.
* `Data_pre.py` & `get_data.py` : Modules d'extraction et de prétraitement des données.
.

## Confidentialité
Les données utilisées pour ce projet appartiennent au laboratoire de recherche et ne peuvent pas être mises en ligne.
