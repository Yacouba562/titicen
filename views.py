from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone
from django.db import models
from django.core.mail import send_mail
from django.conf import settings
from .models import Notification
from django.http import JsonResponse


from .models import Entreprise, Product, Commande


# ─────────────────────────────────────────────
# Pages publiques
# ─────────────────────────────────────────────

def home(request):
    return render(request, 'pages/home.html')

def marketplace(request):
    query = request.GET.get('q', '').strip()
    tous_les_produits = Product.objects.all()

    if query:
        tous_les_produits = tous_les_produits.filter(
            models.Q(nom__icontains=query) |
            models.Q(description__icontains=query) |
            models.Q(categorie__icontains=query)
        )

    return render(request, 'pages/marketplace.html', {
        'produits': tous_les_produits,
        'query': query,
    })
def entreprise(request):
    return render(request, 'pages/entreprise.html')

def service(request):
    return render(request, 'pages/service.html')

def a_propos(request):
    return render(request, 'pages/a-propos.html')

def faq(request):
    return render(request, 'pages/faq.html')

def actualites(request):
    return render(request, 'pages/actualites.html')
def auth_choix_view(request):
    return render(request, 'pages/auth-choix.html')


# ─────────────────────────────────────────────
# Authentification — Entreprises
# ─────────────────────────────────────────────

def inscription_entreprise(request):
    if request.method == 'POST':
        nom        = request.POST.get('nom')
        email      = request.POST.get('email')
        tel        = request.POST.get('telephone')
        cat        = request.POST.get('categorie')
        rc         = request.POST.get('rc')
        nif        = request.POST.get('nif')
        desc       = request.POST.get('description')
        pwd        = request.POST.get('password')
        pwd_confirm = request.POST.get('confirm_password')

        # 1. Vérification des mots de passe
        if pwd != pwd_confirm:
            return render(request, 'pages/inscription.html', {
                'error': 'Les mots de passe ne correspondent pas.',
                'prev_data': request.POST
            })

        # 2. Vérification email unique
        if User.objects.filter(username=email).exists():
            return render(request, 'pages/inscription.html', {
                'error': 'Cet email est déjà utilisé.',
                'prev_data': request.POST
            })

        # 3. Créer le User Django (mot de passe haché automatiquement)
        user = User.objects.create_user(
            username=email,
            email=email,
            password=pwd
        )
        groupe_entreprises, _ = Group.objects.get_or_create(name='Entreprises')
        user.groups.add(groupe_entreprises)


        # 4. Créer l'Entreprise liée au User
        Entreprise.objects.create(
            user=user,          # ← le lien OneToOne
            nom=nom,
            telephone=tel,
            categorie=cat,
            registre_commerce=rc,
            nif=nif,
            description=desc
            # PAS d'email ici — il est sur le User
        )

        # 5. Connecter l'entreprise directement après inscription
        login(request, user)
        return redirect('tableau_bord')

    return render(request, 'pages/inscription.html')


def connexion_entreprise(request):
    if request.method == 'POST':
        email    = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        # authenticate cherche par username — on utilise l'email comme username
        user = authenticate(request, username=email, password=password)

        if user is not None:
            login(request, user)
            return redirect('tableau_bord')
        else:
            return render(request, 'pages/connexion.html', {
                'erreur': 'Email ou mot de passe incorrect.'
            })

    return render(request, 'pages/connexion.html')


# ─────────────────────────────────────────────
# Authentification — Visiteurs
# ─────────────────────────────────────────────

def inscription_visiteur(request):
    if request.method == 'POST':
        nom             = request.POST.get('name', '').strip()
        email           = request.POST.get('email', '').strip()
        password        = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if password != confirm_password:
            messages.error(request, "Les mots de passe ne correspondent pas.")
            return render(request, 'pages/inscription_visiteur.html')

        if User.objects.filter(username=email).exists():
            messages.error(request, "Cet email est déjà utilisé.")
            return render(request, 'pages/inscription_visiteur.html')

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=nom,
        )

        groupe_visiteurs, _ = Group.objects.get_or_create(name='Visiteurs')
        user.groups.add(groupe_visiteurs)

        login(request, user)
        messages.success(request, f"Bienvenue {nom}, votre compte visiteur a été créé !")
        return redirect('home')

    return render(request, 'pages/inscription_visiteur.html')


def connexion_visiteur(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        mdp   = request.POST.get('password', '')

        user = authenticate(request, username=email, password=mdp)

        if user is not None:
            login(request, user)
            return redirect('tableau_bord_visiteur')
        else:
            messages.error(request, "Email ou mot de passe incorrect.")

    return render(request, 'pages/connexion_visiteur.html')


def deconnexion_visiteur(request):
    logout(request)
    messages.info(request, "Vous avez été déconnecté.")
    return redirect('home')


def confirmation_inscription_visiteur(request):
    return render(request, 'pages/confirmation_inscription_visiteur.html')


# ─────────────────────────────────────────────
# Navigation catalogue (public)
# ─────────────────────────────────────────────

def liste_entreprises_par_categorie(request, slug_categorie):
    entreprises = Entreprise.objects.filter(categorie=slug_categorie)
    noms_categories = {
        'AGRO': 'Agroalimentaire',
        'COSM': 'Cosmétiques',
        'ELEC': 'Électroménager',
        'ELECTRONIQUE': 'Électronique',
    }
    return render(request, 'pages/categorie-liste.html', {
        'entreprises': entreprises,
        'nom_categorie': noms_categories.get(slug_categorie, "Entreprises"),
    })


def produits_par_cat(request, slug_categorie):
    query = request.GET.get('q', '').strip()

    # Filtrer par catégorie d'abord
    produits = Product.objects.filter(categorie=slug_categorie)

    # Appliquer la recherche si présente
    if query:
        produits = produits.filter(
            models.Q(nom__icontains=query) |
            models.Q(description__icontains=query)
        )

    noms_categories = {
        'AGRO':        'Agroalimentaire',
        'COSM':        'Produits de beauté',
        'ELEC':        'Électroménager',
        'ELECTRONIQUE':'Électronique',
    }

    categorie_affichage = noms_categories.get(slug_categorie, slug_categorie)

    return render(request, 'pages/liste-produits.html', {
        'produits':      produits,
        'categorie_nom': categorie_affichage,
        'slug':          slug_categorie,
        'query':         query,
    })

def detail_produit(request, product_id):
    produit = get_object_or_404(Product, id=product_id)
    return render(request, 'pages/detail-produit.html', {'produit': produit})


# ─────────────────────────────────────────────
# Panier (session)
# ─────────────────────────────────────────────

def ajouter_au_panier(request, product_id):
    panier = request.session.get('panier', {})
    id_str = str(product_id)
    panier[id_str] = panier.get(id_str, 0) + 1
    request.session['panier'] = panier
    return redirect('detail_produit', product_id=product_id)


def voir_panier(request):
    panier = request.session.get('panier', {})
    items  = []
    total  = 0
    for product_id, quantite in panier.items():
        produit    = get_object_or_404(Product, id=product_id)
        sous_total = produit.prix * quantite
        total     += sous_total
        items.append({'produit': produit, 'quantite': quantite, 'sous_total': sous_total})
    return render(request, 'pages/panier.html', {'panier_items': items, 'total': total})


def vider_panier(request):
    request.session.pop('panier', None)
    return redirect('voir_panier')


def valider_panier(request):
    panier = request.session.get('panier', {})

    if not panier:
        return redirect('voir_panier')

    # ── Préparer le récap panier pour le template GET ──
    panier_items = []
    total = 0
    for product_id, quantite in panier.items():
        produit = get_object_or_404(Product, id=product_id)
        sous_total = produit.prix * quantite
        total += sous_total
        panier_items.append({
            'produit': produit,
            'quantite': quantite,
            'sous_total': sous_total,
        })

    if request.method == 'POST':
        nom       = request.POST.get('nom_complet')
        telephone = request.POST.get('telephone')

        # ── Vérifier le stock de chaque produit avant tout ──
        produits_en_rupture = []
        for item in panier_items:
            if item['produit'].stock < item['quantite']:
                produits_en_rupture.append(
                    f"{item['produit'].nom} "
                    f"(demandé : {item['quantite']}, "
                    f"disponible : {item['produit'].stock})"
                )

        if produits_en_rupture:
            messages.error(
                request,
                f"Stock insuffisant pour : {', '.join(produits_en_rupture)}. "
                "Veuillez ajuster votre panier."
            )
            return redirect('voir_panier')

        # ── Tout est OK : créer les commandes et décrémenter les stocks ──
        for item in panier_items:
            produit  = item['produit']
            quantite = item['quantite']

            commande = Commande.objects.create(
                produit=produit,
                entreprise=produit.entreprise,
                quantite=quantite,
                total=produit.prix * quantite,
                nom_client=nom,
                telephone_client=telephone,
                statut='EN_ATTENTE',
                client=request.user if request.user.is_authenticated else None,
            )

            # Décrémenter le stock
            produit.stock = max(0, produit.stock - quantite)
            produit.save()

            # Notification + email entreprise
            creer_notification(
                destinataire=produit.entreprise,
                type_notif='COMMANDE',
                titre=f"Nouvelle commande — {produit.nom}",
                message=(
                    f"{nom or 'Un client'} a commandé "
                    f"{quantite}× {produit.nom}. "
                    f"Stock restant : {produit.stock}."
                ),
                commande=commande,
            )
            envoyer_email_entreprise(commande)

        # Email récap + notification visiteur connecté
        if request.user.is_authenticated and request.user.email:
            nb = len(panier_items)
            sujet = f"✅ Votre panier a été validé ({nb} article{'s' if nb > 1 else ''})"
            corps = (
                f"Bonjour {nom or ''},\n\n"
                f"Votre commande de {nb} article(s) "
                f"({total} DA au total) a bien été enregistrée sur TITICEN.\n\n"
                "Merci !\nL'équipe TITICEN"
            )
            try:
                send_mail(sujet, corps, settings.DEFAULT_FROM_EMAIL, [request.user.email])
            except Exception:
                pass

            creer_notification(
                destinataire=request.user,
                type_notif='COMMANDE',
                titre=f"Panier validé — {nb} article{'s' if nb > 1 else ''}",
                message=f"Votre commande de {nb} article(s) a bien été enregistrée.",
            )

        # Vider le panier
        request.session['panier'] = {}

        return render(request, 'pages/confirmation_commande.html', {'panier_valide': True})

    # GET — afficher le formulaire avec le récap
    return render(request, 'pages/formulaire_commande_panier.html', {
        'panier_items': panier_items,
        'total': total,
    })

def envoyer_email_entreprise(commande):
    """Notifie l'entreprise qu'elle a reçu une nouvelle commande."""
    produit_nom = commande.produit.nom if commande.produit else "Produit supprimé"
    sujet = f"🛒 Nouvelle commande — {produit_nom}"
    corps = f"""Bonjour,
 
Vous avez reçu une nouvelle commande sur TITICEN.
 
───────────────────────────
  Produit  : {produit_nom}
  Quantité : {commande.quantite}
  Total    : {commande.total} DA
  Client   : {commande.nom_client or "Non renseigné"}
  Tél.     : {commande.telephone_client or "Non renseigné"}
  Date     : {commande.date_commande.strftime("%d/%m/%Y à %H:%M")}
───────────────────────────
 
Connectez-vous à votre tableau de bord pour traiter cette commande :
https://titicen.com/commandes/
 
L'équipe TITICEN
"""
    destinataire = commande.entreprise.email
    if destinataire:
        try:
            send_mail(sujet, corps, settings.DEFAULT_FROM_EMAIL, [destinataire])
        except Exception:
            pass   # on ne bloque pas la commande si l'email échoue
 
 
def envoyer_email_visiteur(commande, email_visiteur):
    """Confirme la commande au visiteur/acheteur."""
    produit_nom = commande.produit.nom if commande.produit else "Produit"
    sujet = f"✅ Commande confirmée — {produit_nom}"
    corps = f"""Bonjour {commande.nom_client or ""},
 
Votre commande a bien été enregistrée sur TITICEN. L'entreprise va vous contacter prochainement.
 
───────────────────────────
  Produit  : {produit_nom}
  Quantité : {commande.quantite}
  Total    : {commande.total} DA
  Statut   : En attente de traitement
───────────────────────────
 
Merci de votre confiance.
L'équipe TITICEN
"""
    try:
        send_mail(sujet, corps, settings.DEFAULT_FROM_EMAIL, [email_visiteur])
    except Exception:
        pass
 
 
def creer_notification(destinataire, type_notif, titre, message, commande=None):
    """Crée une notification en base pour l'interface."""
    Notification.objects.create(
        destinataire=destinataire,
        type_notif=type_notif,
        titre=titre,
        message=message,
        commande=commande,
    )

# ─────────────────────────────────────────────
# Commande directe (sans panier)
# ─────────────────────────────────────────────

def finaliser_commande_directe(request, product_id):
    produit = get_object_or_404(Product, id=product_id)
 
    # ── Bloquer si rupture de stock ──
    if not produit.en_stock:
        messages.error(request, "Ce produit est actuellement en rupture de stock.")
        return redirect('detail_produit', product_id=product_id)
 
    if request.method == 'POST':
        nom_saisi = request.POST.get('nom_complet')
        tel_saisi = request.POST.get('telephone')
 
        commande = Commande.objects.create(
            produit=produit,
            entreprise=produit.entreprise,
            quantite=1,
            total=produit.prix,
            nom_client=nom_saisi,
            telephone_client=tel_saisi,
            statut='EN_ATTENTE',
            client=request.user if request.user.is_authenticated else None,
        )
 
        # ── Décrémenter le stock ──
        produit.stock = max(0, produit.stock - 1)
        produit.save()
 
        # ── Notification interface → entreprise ──
        creer_notification(
            destinataire=produit.entreprise,
            type_notif='COMMANDE',
            titre=f"Nouvelle commande — {produit.nom}",
            message=f"{nom_saisi or 'Un client'} a commandé {produit.nom} ({produit.prix} DA). Stock restant : {produit.stock}.",
            commande=commande,
        )
 
        # ── Email → entreprise ──
        envoyer_email_entreprise(commande)
 
        # ── Email + notification → visiteur connecté ──
        if request.user.is_authenticated and request.user.email:
            envoyer_email_visiteur(commande, request.user.email)
            creer_notification(
                destinataire=request.user,
                type_notif='COMMANDE',
                titre=f"Commande confirmée — {produit.nom}",
                message=f"Votre commande de {produit.nom} ({produit.prix} DA) a bien été enregistrée.",
                commande=commande,
            )
 
        return redirect('confirmation_commande', product_id=produit.id)
 
    return render(request, 'pages/formulaire_commande.html', {'produit': produit})


def confirmation_commande(request, product_id):
    produit = get_object_or_404(Product, id=product_id)
    return render(request, 'pages/confirmation_commande.html', {'produit': produit})


# ─────────────────────────────────────────────
# Dashboard — Entreprise
# ─────────────────────────────────────────────

@login_required
def tableau_bord(request):
    nombre_produits    = Product.objects.filter(entreprise=request.user).count()
    commandes_en_cours = Commande.objects.filter(entreprise=request.user, statut='EN_ATTENTE').count()

    mois_actuel    = timezone.now().month
    resultat_ventes = Commande.objects.filter(
        entreprise=request.user,
        statut='LIVRE',
        date_commande__month=mois_actuel,
    ).aggregate(Sum('total'))

    return render(request, 'pages/tableau_bord.html', {
        'nombre_produits':    nombre_produits,
        'commandes_en_cours': commandes_en_cours,
        'ventes_total':       resultat_ventes['total__sum'] or 0,
    })


@login_required
def ajouter_produit(request):
    if request.method == 'POST':
        nom         = request.POST.get('nom', '').strip()
        description = request.POST.get('description', '').strip()
        categorie   = request.POST.get('categorie', '').strip()
        image       = request.FILES.get('image')
        stock=request.POST.get('stock', 0),

        # Validation basique du prix
        try:
            prix = float(request.POST.get('prix', ''))
            if prix <= 0:
                raise ValueError
        except ValueError:
            messages.error(request, "Veuillez entrer un prix valide.")
            return render(request, 'pages/ajouter_produit.html')

        Product.objects.create(
            entreprise=request.user,
            nom=nom,
            description=description,
            prix=prix,
            categorie=categorie,
            image=image,
        )
        messages.success(request, f'Produit "{nom}" ajouté avec succès.')
        return redirect('tableau_bord')

    return render(request, 'pages/ajouter_produit.html')


@login_required
def liste_produits(request):
    mes_produits = Product.objects.filter(entreprise=request.user).order_by('-date_ajout')
    return render(request, 'pages/liste_produits.html', {'produits': mes_produits})


@login_required
def modifier_produit(request, pk):
    produit = get_object_or_404(Product, pk=pk, entreprise=request.user)

    if request.method == 'POST':
        produit.nom         = request.POST.get('nom', produit.nom).strip()
        produit.description = request.POST.get('description', produit.description).strip()
        produit.categorie   = request.POST.get('categorie', produit.categorie).strip()
        produit.stock       = request.POST.get('stock', 0)

        try:
            prix = float(request.POST.get('prix', ''))
            if prix <= 0:
                raise ValueError
            produit.prix = prix
        except ValueError:
            messages.error(request, "Veuillez entrer un prix valide.")
            return render(request, 'pages/modifier_produit.html', {'produit': produit})

        nouvelle_image = request.FILES.get('image')
        if nouvelle_image:
            produit.image = nouvelle_image

        produit.save()
        messages.success(request, "Produit mis à jour.")
        return redirect('liste_produits')

    return render(request, 'pages/modifier_produit.html', {'produit': produit})


@login_required
def supprimer_produit(request, pk):
    produit = get_object_or_404(Product, pk=pk, entreprise=request.user)
    if request.method == 'POST':
        produit.delete()
        messages.success(request, "Produit supprimé.")
        return redirect('liste_produits')
    return render(request, 'pages/confirmer_suppression.html', {'produit': produit})


@login_required
def liste_commandes(request):
    commandes = Commande.objects.filter(entreprise=request.user).order_by('-date_commande')
    return render(request, 'pages/liste_commandes.html', {'commandes': commandes})


@login_required
def changer_statut_commande(request, pk):
    commande = get_object_or_404(Commande, pk=pk, entreprise=request.user)
    commande.statut = 'LIVRE'
    commande.save()
 
    # Notifier le visiteur s'il est connu
    if commande.client:
        produit_nom = commande.produit.nom if commande.produit else "votre commande"
 
        creer_notification(
            destinataire=commande.client,
            type_notif='LIVRAISON',
            titre=f"Commande livrée — {produit_nom}",
            message=f"Bonne nouvelle ! Votre commande de {produit_nom} a été marquée comme livrée.",
            commande=commande,
        )
 
        if commande.client.email:
            sujet = f"📦 Commande livrée — {produit_nom}"
            corps = f"""Bonjour {commande.client.first_name or commande.client.username},
 
Votre commande de {produit_nom} a été confirmée comme livrée par l'entreprise.
 
Si vous avez des questions, contactez-nous à contact@titicen.com.
 
L'équipe TITICEN
"""
            try:
                send_mail(sujet, corps, settings.DEFAULT_FROM_EMAIL, [commande.client.email])
            except Exception:
                pass
 
    return redirect('liste_commandes')


# ─────────────────────────────────────────────
# Dashboard — Visiteur
# ─────────────────────────────────────────────

@login_required(login_url='/connexion-visiteur/')
def tableau_bord_visiteur(request):
    # CORRECTION : filtrer par client=request.user (FK directe)
    # au lieu de nom_client=request.user.first_name (non unique)
    commandes = Commande.objects.filter(
        client=request.user
    ).order_by('-date_commande')

    total_commandes   = commandes.count()
    commandes_actives = commandes.filter(statut='EN_ATTENTE').count()

    return render(request, 'pages/tableau_bord_visiteur.html', {
        'total_commandes':    total_commandes,
        'commandes_actives':  commandes_actives,
        'dernieres_commandes': commandes[:5],
    })

@login_required
def api_notifications(request):
    """Retourne les 15 dernières notifications de l'utilisateur en JSON."""
    notifs = Notification.objects.filter(
        destinataire=request.user
    ).select_related('commande')[:15]
 
    non_lues = Notification.objects.filter(
        destinataire=request.user, lue=False
    ).count()
 
    data = []
    for n in notifs:
        if n.commande:
            url = f"/notifications/lire/{n.pk}/"
        else:
            url = f"/notifications/lire/{n.pk}/"
        data.append({
            'id':      n.pk,
            'type':    n.type_notif,
            'titre':   n.titre,
            'message': n.message,
            'lue':     n.lue,
            'date':    n.date_creation.strftime("%d/%m/%Y · %H:%M"),
            'url':     url,
        })
 
    return JsonResponse({'notifications': data, 'non_lues': non_lues})
 
 
@login_required
def marquer_notifications_lues(request):
    """Marque toutes les notifications de l'utilisateur comme lues."""
    Notification.objects.filter(
        destinataire=request.user,
        lue=False
    ).update(lue=True)
 
    # Retour à la page précédente (ou tableau de bord)
    next_url = request.GET.get('next', 'tableau_bord')
    return redirect(next_url)
 
 
@login_required
def marquer_une_notification_lue(request, notif_id):
    """Marque une seule notification comme lue et redirige vers la commande."""
    notif = get_object_or_404(Notification, pk=notif_id, destinataire=request.user)
    notif.lue = True
    notif.save()
    return redirect('liste_commandes')


def contact_faq(request):
    if request.method == 'POST':
        nom     = request.POST.get('nom', '').strip()
        email   = request.POST.get('email', '').strip()
        sujet   = request.POST.get('sujet', '').strip()
        message = request.POST.get('message', '').strip()

        if nom and email and message:
            try:
                send_mail(
                    subject=f'[TITICEN FAQ] {sujet or "Nouvelle question"}',
                    message=f'De : {nom} <{email}>\n\n{message}',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=['titicen1808@gmail.com'],
                    fail_silently=False,
                )
                messages.success(request, 'Votre message a bien été envoyé. Nous vous répondrons sous 24h.')
            except Exception:
                messages.error(request, 'Une erreur est survenue. Réessayez ou contactez-nous directement.')
        else:
            messages.error(request, 'Veuillez remplir tous les champs.')

    return redirect('faq')

@login_required
def modifier_profil_entreprise(request):
    # Récupérer le profil entreprise lié à l'utilisateur connecté
    entreprise = get_object_or_404(Entreprise, user=request.user)

    if request.method == 'POST':
        # Informations de base
        entreprise.nom         = request.POST.get('nom', entreprise.nom)
        entreprise.description = request.POST.get('description', entreprise.description)
        entreprise.categorie   = request.POST.get('categorie', entreprise.categorie)

        # Contact
        entreprise.telephone   = request.POST.get('telephone', entreprise.telephone)
        entreprise.adresse     = request.POST.get('adresse', entreprise.adresse)
        entreprise.site_web    = request.POST.get('site_web', entreprise.site_web)

        # Informations légales
        entreprise.registre_commerce = request.POST.get('registre_commerce', entreprise.registre_commerce)
        entreprise.nif               = request.POST.get('nif', entreprise.nif)

        # Email — on met à jour aussi le User Django
        nouvel_email = request.POST.get('email', '').strip()
        if nouvel_email and nouvel_email != request.user.email:
            # Vérifier que l'email n'est pas déjà pris par un autre compte
            if User.objects.filter(email=nouvel_email).exclude(pk=request.user.pk).exists():
                messages.error(request, "Cet email est déjà utilisé par un autre compte.")
                return render(request, 'pages/modifier_profil_entreprise.html', {
                    'entreprise': entreprise
                })
            request.user.email    = nouvel_email
            request.user.username = nouvel_email
            request.user.save()

        # Logo — seulement si un nouveau fichier est envoyé
        nouveau_logo = request.FILES.get('logo')
        if nouveau_logo:
            entreprise.logo = nouveau_logo

        entreprise.save()
        messages.success(request, "Votre profil a été mis à jour avec succès.")
        return redirect('modifier_profil_entreprise')

    return render(request, 'pages/modifier_profil_entreprise.html', {
        'entreprise': entreprise
    })