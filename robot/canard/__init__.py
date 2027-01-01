"""Programme embarqué du robot CANARD (Raspberry Pi 4)."""
__version__ = "0.1.0"

import os

# À régler avant d'importer numpy. Sur les petites matrices du QP, plusieurs fils se gênent (calcul 4 fois plus lent)
# et prendraient les cœurs dont la boucle de commande a besoin.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
