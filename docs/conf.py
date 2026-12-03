# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

import importlib.util
from importlib.metadata import metadata


extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.autosectionlabel',
    'sphinx.ext.coverage',
    'sphinx.ext.doctest',
    'sphinx.ext.extlinks',
    'sphinx.ext.intersphinx',
    'sphinx.ext.viewcode',
]
if importlib.util.find_spec('sphinx_copybutton'):
    extensions.append('sphinx_copybutton')

intersphinx_mapping = {'python': ('https://docs.python.org/3', None)}
source_suffix = '.rst'
master_doc = 'index'

bidict_metadata = metadata('bidict')  # bidict must be installed
project = bidict_metadata['Name']
author_email = bidict_metadata['Author-email']  # "Name <email>"
author = author_email.split('<')[0].strip() if author_email else 'Joshua Bronson'
copyright = f'2009-2026 {author}'
release = bidict_metadata['Version']
version = '.'.join(release.split('.')[:2])

exclude_patterns = ['_build']
modindex_common_prefix = ['bidict.']

html_theme = 'furo'
html_title = 'bidict'
html_favicon = '_static/favicon.ico'
html_static_path = ['_static']
html_js_files = ['custom.js']
html_last_updated_fmt = '%b %d, %Y'
html_sidebars = {
    '**': [
        'sidebar/brand.html',
        'sidebar/search.html',
        'sidebar/scroll-start.html',
        'sidebar/navigation.html',
        'sidebar/scroll-end.html',
    ],
}
html_split_index = True
html_show_sourcelink = False
html_show_sphinx = False
html_show_copyright = True
htmlhelp_basename = 'bidictdoc'

extlinks = {'issue': ('https://github.com/jab/bidict/issues/%s', '#%s')}

linkcheck_ignore = [
    r'https://codecov\.io/.*',  # gives 405 for HEAD requests
    r'https://pypistats\.org/.*',  # unreliable
    # Links for readers on GitHub, which don't work on readthedocs.io:
    r'docs/learning-from-bidict\.rst',
    r'CHANGELOG\.rst',
    r'docs/intro\.rst',
    r'CONTRIBUTING\.rst',
    r'CODE_OF_CONDUCT\.rst',
]
linkcheck_timeout = 10

nitpicky = True
nitpick_ignore_regex = [
    # https://github.com/sphinx-doc/sphinx/issues/10974
    ('py:(class|obj)', r'(bidict\._typing\.)?(KT|VT|DT|Maplike|MapOrItems|MissingT)'),
    ('py:class', r'(bidict\._base\.)?BT'),
    # Private view classes that keys(), values() and items() are annotated to return.
    ('py:class', r'bidict\._base\._(Keys|Items)View'),
    ('py:class', r'bidict\._orderedbase\._OrderedBidictValuesView'),
]

autosectionlabel_prefix_document = True
autodoc_typehints = 'description'
copybutton_prompt_text = '>>> '
