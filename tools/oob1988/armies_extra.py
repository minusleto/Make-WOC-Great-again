#!/usr/bin/env python3
"""Add Iraq, Iran and Yugoslavia to the 1988 starting armies."""
import os
import runpy

g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'armies.py'), run_name='armies')
T, Army, TEMPLATES = g['T'], g['Army'], g['TEMPLATES']

# These countries have only the basic starting technologies: no support companies, no anti-air.
TEMPLATES.update({
    'IRQ': {
        'Armoured Division IQ': T('3Т / 2Т / 3БМП / 2А'),
        'Mechanised Division IQ': T('3Т / 5БТР / 2А'),
        'Infantry Division IQ': T('4П / 4П / 2Абукс 1ПТбукс'),
        'Republican Guard Division': T('4Т / 4БМП / 3А'),
        'Special Forces Brigade': T('3П'),
    },
    'PER': {
        'Armoured Division IR': T('3Т / 3БТР / 3БТР / 2А'),
        'Infantry Division IR': T('3П / 3П / 1Т / 2Абукс'),
        'Sepah Division': T('4Ирр / 4Ирр / 1Абукс'),
        'Airborne Brigade IR': T('3ПД'),
    },
    'YUG': {
        'Tank Brigade': T('2Т / 1БТР / 1А'),
        'Mechanised Brigade': T('3БТР / 1Т / 1А'),
        'Mountain Brigade': T('3Г / 1Абукс'),
        'Infantry Division YU': T('4П / 3П / 2Абукс 1ПТбукс'),
    },
})

A = {}

# Iraq: 5 armoured, 3 mechanised, 30 infantry divisions (LoC 1987), Republican Guard of
# about 28 brigades (CSIS, early 1988) as 8 divisions, 6 special forces brigades.
a = A['IRQ'] = Army()
south = 'Basrah Nasiriyah Samawah Basrah'
north = 'Sulaymaniyah Erbil Mosul Duhok'
a.add('Armoured Division IQ', 5, 'IRQ', 'Basrah Baghdad Sulaymaniyah Basrah Nasiriyah', 0.45, 0.9, suffix='Armoured Division')
a.add('Mechanised Division IQ', 3, 'IRQ', 'Basrah Baghdad Erbil', 0.4, 0.9, suffix='Mechanised Division')
a.add('Infantry Division IQ', 14, 'IRQ', south, 0.35, 0.8, suffix='Infantry Division')
a.add('Infantry Division IQ', 8, 'IRQ', 'Baghdad Tikrit Karbala Najaf', 0.3, 0.8, suffix='Infantry Division')
a.add('Infantry Division IQ', 8, 'IRQ', north, 0.3, 0.7, suffix='Infantry Division')
a.add('Republican Guard Division', 8, 'IRQ', 'Baghdad Basrah', 0.6, suffix='Republican Guard Division')
a.add('Special Forces Brigade', 6, 'IRQ', 'Baghdad Basrah Sulaymaniyah', 0.55)

# Iran: the army (305 thousand) and the Revolutionary Guard (about 300 thousand), CRS 1988.
# The number of divisions is an estimate.
a = A['PER'] = Army()
front = 'Ahvaz Kermānshāhān Sanandaj Ahvaz Orumiyeh'
a.add('Armoured Division IR', 4, 'PER', 'Ahvaz Kermānshāhān Ahvaz Tehran', 0.4, 0.6, suffix='Armoured Division')
a.add('Infantry Division IR', 6, 'PER', front, 0.35, 0.7, suffix='Infantry Division')
a.add('Sepah Division', 16, 'PER', front, 0.4, 0.7, suffix='Guard Corps Division')
a.add('Sepah Division', 8, 'PER', 'Tehran Isfahan Tabriz Mashhad Shiraz', 0.25, 0.5, suffix='Guard Corps Division')
a.add('Airborne Brigade IR', 2, 'PER', 'Shiraz Tehran', 0.5, names=['55th Airborne Brigade', '23rd Special Forces Brigade'])

# Yugoslavia: 29 brigades in the new corps structure and the two remaining infantry divisions.
# The split between brigade types is an estimate.
a = A['YUG'] = Army()
a.add('Tank Brigade', 9, 'YUG', 'Belgrade Novi_Sad Zagreb Sremska_Mitrovica Zrenjanin Skopje', 0.3, 0.9)
a.add('Mechanised Brigade', 11, 'YUG', 'Belgrade Zagreb Ljubljana Sarajevo Osijek Pančevo Užice', 0.3, 0.8)
a.add('Mountain Brigade', 9, 'YUG', 'Ljubljana Sarajevo Mostar Podgorica Prizren Tetovo Karlovac', 0.35, 0.8)
a.add('Infantry Division YU', 2, 'YUG', 'Prishtina Skopje', 0.25, 0.7, suffix='Proletarian Infantry Division')
