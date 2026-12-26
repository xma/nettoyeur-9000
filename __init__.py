from calibre.customize import InterfaceActionBase


class LibraryCleanerPlugin(InterfaceActionBase):
    name                    = 'Library Cleaner'
    description             = 'Fast, non-destructive Calibre library hygiene: titles, authors, series, tags, covers, and O(N) deduplication.'
    supported_platforms     = ['windows', 'osx', 'linux']
    author                  = 'xma & AI'
    version                 = (3, 14, 10)
    minimum_calibre_version = (5, 0, 0)
    actual_plugin           = 'calibre_plugins.library_cleaner.ui:LibraryCleanerAction'

    def is_customizable(self):
        return False
