from calibre.customize import InterfaceActionBase

class Nettoyeur9000Plugin(InterfaceActionBase):
    name                    = 'Nettoyeur 9000'
    description             = 'Edition Integrale (Steps 1-17) : titres, auteurs, series, tags, deduplication O(1) & Kobo.'
    supported_platforms     = ['windows', 'osx', 'linux']
    author                  = 'xma & AI'
    version                 = (3, 10, 0)
    minimum_calibre_version = (5, 0, 0)
    actual_plugin           = 'calibre_plugins.nettoyeur_9000.ui:Nettoyeur9000Action'
    def is_customizable(self): return False
