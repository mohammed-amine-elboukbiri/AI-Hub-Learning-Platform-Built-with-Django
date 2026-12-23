from django import template

from core import libelles

register = template.Library()


@register.filter(name='split')
def split_filter(value, delimiter=','):
    """Split a string into a list by delimiter."""
    if isinstance(value, str):
        return value.split(delimiter)
    return value



@register.filter(name='libelle')
def libelle_filter(value):
    """Nom français d'un code interne."""
    return libelles.libelle(value)


@register.filter(name='lignes')
def lignes_filter(value):
    """Couples (libellé, valeur) traduits d'un dictionnaire."""
    return libelles.lignes(value)
