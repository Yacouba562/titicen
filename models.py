from django.db import models
from django.contrib.auth.models import User


# --- Choix de catégories (source unique pour éviter les incohérences) ---
CATEGORIE_CHOICES = [
    ('AGRO', 'Agroalimentaire'),
    ('COSM', 'Produits de beauté'),
    ('ELEC', 'Électroménager'),
    ('ELECTRONIQUE', 'Électronique'),
]


class Entreprise(models.Model):
    # --- Lien vers le compte Django (auth) ---
    # OneToOneField : une entreprise = un seul User, et un User = une seule entreprise
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='entreprise'
    )

    # --- Informations de base ---
    nom = models.CharField(max_length=100)
    logo = models.ImageField(upload_to='logos_entreprises/', null=True, blank=True)
    description = models.TextField(null=True, blank=True)

    # --- Informations légales ---
    registre_commerce = models.CharField(max_length=50, null=True, blank=True)
    nif = models.CharField(max_length=50, null=True, blank=True)

    # SUPPRIMÉ : mot_de_passe = models.CharField(...)
    # Le mot de passe est géré par Django via User.set_password() — jamais en clair.

    # --- Catégorie ---
    categorie = models.CharField(
        max_length=20,
        choices=CATEGORIE_CHOICES,
        null=True,
        blank=True
    )

    # --- Contact ---
    # L'email est sur le User Django (user.email) — on le garde ici pour affichage rapide
    telephone = models.CharField(max_length=20)
    adresse = models.CharField(max_length=255, null=True, blank=True)
    site_web = models.URLField(null=True, blank=True)

    # --- Meta ---
    date_inscription = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nom

    @property
    def email(self):
        """Accès pratique à l'email via le User lié."""
        return self.user.email


class Product(models.Model):
    nom = models.CharField(max_length=200)
    description = models.TextField()
    prix = models.DecimalField(max_digits=10, decimal_places=2)
    categorie = models.CharField(max_length=20, choices=CATEGORIE_CHOICES)
    image = models.ImageField(upload_to='produits/')
    date_ajout = models.DateTimeField(auto_now_add=True)
    
    # Lien vers le User Django (propriétaire du produit = l'entreprise connectée)
    entreprise = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='produits'
    )
    stock = models.PositiveIntegerField(default=0)


    def __str__(self):
        return self.nom
    
    @property
    def en_stock(self):
        return self.stock > 0


class Commande(models.Model):
    STATUTS = [
        ('EN_ATTENTE', 'En attente'),
        ('LIVRE', 'Livré'),
        ('ANNULE', 'Annulé'),
    ]

    entreprise = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='commandes_recues'
    )
    produit = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    quantite = models.PositiveIntegerField(default=1)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    statut = models.CharField(max_length=20, choices=STATUTS, default='EN_ATTENTE')
    date_commande = models.DateTimeField(auto_now_add=True)

    # Informations client (acheteur)
    nom_client = models.CharField(max_length=100, null=True, blank=True)
    telephone_client = models.CharField(max_length=20, null=True, blank=True)

    # CORRECTION BUG : lien direct vers le User visiteur (pour le dashboard visiteur)
    # Permet de filtrer par client=request.user au lieu du prénom (qui n'est pas unique)
    client = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='commandes_passees'
    )

    def __str__(self):
        produit_nom = self.produit.nom if self.produit else 'Produit supprimé'
        return f"Commande de {produit_nom} — {self.statut}"

class Notification(models.Model):
    TYPES = [
        ('COMMANDE', 'Nouvelle commande'),
        ('LIVRAISON', 'Commande livrée'),
        ('INFO', 'Information'),
    ]

    destinataire = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    type_notif   = models.CharField(max_length=20, choices=TYPES, default='INFO')
    titre        = models.CharField(max_length=150)
    message      = models.TextField()
    lue          = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)

    # Lien optionnel vers la commande concernée
    commande = models.ForeignKey(
        'Commande',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='notifications'
    )

    class Meta:
        ordering = ['-date_creation']

    def __str__(self):
        return f"[{self.type_notif}] {self.titre} → {self.destinataire.username}"