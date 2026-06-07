def user_type(request):
    is_entreprise = False
    is_visiteur = False
    
    if request.user.is_authenticated:
        is_entreprise = request.user.groups.filter(name='Entreprises').exists()
        is_visiteur = request.user.groups.filter(name='Visiteurs').exists()
    
    return {
        'is_entreprise': is_entreprise,
        'is_visiteur': is_visiteur,
    }