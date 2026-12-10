# -*- coding: utf-8 -*-

from . import GeneralMap as GM, PreProcess as PrP, ConvertFix as CF
from . import PostProcess as PP
import aksharamukha.ScriptMap.EastIndic.SiddhamRanjana as SR
import aksharamukha.FallBack as FB
import string
import re
from functools import cmp_to_key, lru_cache
import json
from . import gimeltra

### Mapping : https://viss.wordpress.com/2015/05/17/how-to-transcribe-pa%E1%B8%B7i-in-lanna-and-burmese/ ###
### Assmae kva -> becomes kba ## Check Assamese Wikipedia
### ITRANS features like comments implement
### Check Aksharamukha Todo list... and cross check and implement that
### Add HK-Itrans Option of Vishvas Vasuki
### Remove Diacritics
### Add space before punctiations and then remove it

# Sort Functions

def TamilSort(x,y):
    if('\u0B83' in x[0] and len(x[0]) != 1):
        return -1
    elif(x[0] < y[0]):
        return 1
    else:
        return 0

def lenSort(x,y):
    if(len(x[0]) > len(y[0])):
        return -1
    else:
        return 0

# The character-pair maps below depend only on the source and target scripts,
# never on the text, so each is built once per script pair and cached. Building
# them (about 1,000 pairs, sorted twice) used to happen on every call and was most
# of the cost of converting a short string. Each map is returned as a tuple so
# no caller can change the cached copy; it is only ever iterated.

@lru_cache(maxsize=None)
def _interPairs(Source):
    """Pairs for convertInter: Source -> the internal script, longest first."""
    ScriptAll = GM.Vowels+GM.Consonants+GM.CombiningSigns+GM.Numerals+GM.Signs+GM.Aytham
    SourceScript = GM.CrunchSymbols(ScriptAll,Source)
    TargetScript = GM.CrunchSymbols(ScriptAll,GM.Inter)
    return tuple(sorted(zip(SourceScript,TargetScript),key=cmp_to_key(lenSort)))

@lru_cache(maxsize=None)
def _charPairs(Source,Target,Mode):
    """Pairs for the main replacement loop of convertScript.

    Mode says which branch of convertScript asks, since each marks some
    character groups differently:
    'LatinIndic': Source is the internal script; vowel signs get DepV in front.
    'IndicIndic': plain pairs.
    'IndicLatin': Roman consonants get Schwa after, Roman vowels DepV in front.
    """
    Schwa = '\uF000'
    DepV = '\u1E7F'
    charPairs = []
    for charList in GM.ScriptAll:
        # Crunch all related characters into a list
        SourceScript = GM.CrunchSymbols(GM.retCharList(charList),Source)
        TargetScript = GM.CrunchSymbols(GM.retCharList(charList),Target)
        if Mode == 'LatinIndic' and charList == 'VowelSigns':
            # Add DepVSign to all VowelSigns to differentiate from Independent Vowels
            SourceScript = [DepV+x for x in GM.CrunchSymbols(GM.VowelSigns,Source)]
        elif Mode == 'IndicLatin' and charList == 'Consonants':
            # Add Schwa to all Roman consonants. Basically, the Roman script is "Indianized"
            TargetScript = [x+Schwa for x in GM.CrunchSymbols(GM.Consonants,Target)]
        elif Mode == 'IndicLatin' and charList == 'Vowels':
            # Add DepVSign to all Independent vowel to differentiate from vowel sign.
            TargetScript = [DepV+x for x in GM.CrunchSymbols(GM.Vowels,Target)]
        # Create a Tuple for the conversion pair
        ScriptMap = list(zip(SourceScript,TargetScript))
        # Sort the mapping in descending order. Longer Characters are to be replaced first. ऍˇ > ऍ
        ScriptMap.sort(reverse=True)
        charPairs = charPairs + ScriptMap
    # Sort based on Length - Longest first
    return tuple(sorted(charPairs,key=cmp_to_key(lenSort)))

def _hasOm(sOm,Strng):
    """True if the Om pattern can match anywhere in Strng.

    Every Om substitution in convertScript needs sOm to match somewhere, so when
    it can't, all of them can be skipped. The four big punctuation patterns
    cost tens of milliseconds on a long text even when there is no Om in it.
    sOm is used as a regex there (Velthuis 'o.m'), so it is tested as one here too.
    """
    return re.search(sOm, Strng) is not None

def convertInter(Strng,Source):
    for x,y in _interPairs(Source):
        Strng = Strng.replace(x,y)

    #print(Strng)

    return Strng

# Conversion Module
def convertScript(Strng,Source,Target):
    #print("I am here")

    charPairs=[];
    Schwa = '\uF000'
    DepV = '\u1E7F'


    ## Itrans Comments ##

    if Source in GM.LatinScripts and Target in GM.IndicScripts:
        try:
            Strng = getattr(CF,"Fix"+Source)(Strng,reverse=True)
        except AttributeError:
            pass
            #print #"Fix"+Target+" doesn't exist - Reverse"

       #short u
        if Source in ['IAST', 'ISO', 'ISOPali', 'Titus']:
            Strng = Strng.replace('ŭ', 'u\u00D7') # special explicit Virama

        ## Joiners {} : ZWNJ : () : ZWJ
        Strng = Strng.replace("{}", "\u200C")
        Strng = Strng.replace("()", "\u200D")

        Strng = CF.VedicSvarasLatinIndic(Strng, Source)

        punc =  '(' + '|'.join(["\u005C"+x for x in list(string.punctuation)]+ ['\s']
                    + [x.replace('.', '\.') for x in GM.CrunchSymbols(GM.Signs,Source)[1:3]]) + ')'

        sOm, tOm = GM.CrunchList('OmMap', Source)[0],GM.CrunchList('OmMap', Target)[0]

        if _hasOm(sOm, Strng):
            Strng = re.sub(punc + sOm + punc, r'\1' + tOm + r'\2', Strng)
            Strng = re.sub('^' + sOm + punc, tOm + r'\1', Strng)
            Strng = re.sub(punc + sOm + '$', r'\1' + tOm, Strng)
            Strng = re.sub('^' + sOm + '$', tOm, Strng)

            punc = '(\s)'

            Strng = re.sub(punc + sOm + punc, r'\1' + tOm + r'\2', Strng)
            Strng = re.sub('^' + sOm + punc, tOm + r'\1', Strng)
            Strng = re.sub(punc + sOm + '$', r'\1' + tOm, Strng)
            Strng = re.sub('^' + sOm + '$', tOm, Strng)

        SourceOld = Source

        Strng = convertInter(Strng,Source)
        Source = GM.Inter
        Strng = PrP.RomanPreFix(Strng,Source)

        #print(Strng)
        ## HK l_R l_RR

        Strng = Strng.replace("ṿ×_","ṿ")
        Strng = Strng.replace("ṿ×_","ṿ")

        ha = GM.CrunchSymbols(GM.Consonants,Source)[32]
        charPairs = _charPairs(Source, Target, 'LatinIndic')

        # Perform replacement sequentially for each character group
        for x,y in charPairs:
            #print(x, '-->', y)
            Strng = Strng.replace(x,y)
            #print(Strng)

        ## a_i => a<dev>i<dev> ; a_u = a<dev>u<dev>
        Strng=Strng.replace('_' + GM.CrunchSymbols(GM.Vowels,Target)[2],  GM.CrunchSymbols(GM.Vowels,Target)[2])
        Strng=Strng.replace('_' + GM.CrunchSymbols(GM.Vowels,Target)[4],  GM.CrunchSymbols(GM.Vowels,Target)[4])

        ## Joiners Vir + ZWJ
        vir = GM.CrunchList('ViramaMap', Target)[0]
        Strng = Strng.replace(vir + "[]", "\u200D" + vir)

        if Source in ['Inter']:
            Strng = Strng.replace('\u00D7', vir) # special explicit Virama

        #print Strng

        #print(Strng)

        # Apply Fixes on the Output based on the Script
        Strng = CF.FixIndicOutput(Strng, Source, Target)

        #print(Strng)

    elif Source in GM.LatinScripts and Target in GM.LatinScripts:
        try:
            Strng = getattr(CF,"Fix"+Source)(Strng,reverse=True)
        except AttributeError:
            pass
            #print #"Fix"+Target+" doesn't exist - Reverse"

        ScriptAll = GM.Vowels+GM.Consonants+GM.CombiningSigns+GM.Numerals+GM.Signs+GM.Aytham

        Strng = convertInter(Strng,Source)

        SourceScript = GM.CrunchSymbols(ScriptAll,GM.Inter)
        TargetScript = GM.CrunchSymbols(ScriptAll, Target)
        ScriptMapAll = list(zip(SourceScript,TargetScript))

        for x,y in ScriptMapAll:
            Strng = Strng.replace(x,y)

        Strng = CF.PostFixRomanOutput(Strng,Source,Target)

    elif Source in GM.IndicScripts and Target in GM.IndicScripts:
        Strng = PrP.RemoveJoiners(Strng)

        Strng = CF.ShiftDiacritics(Strng,Source,reverse=True)
        try:
            Strng = getattr(CF,"Fix"+Source)(Strng,reverse=True)
        except AttributeError:
            pass
            #print #"Fix"+Target+" doesn't exist - Reverse"

        punc =  '(' + '|'.join(["\u005C"+x for x in list(string.punctuation)]+ ['\s']
                    + [x.replace('.', '\.') for x in GM.CrunchSymbols(GM.Signs,Source)[1:3]]) + ')'

        sOm, tOm = GM.CrunchList('OmMap', Source)[0],GM.CrunchList('OmMap', Target)[0]

        if len(sOm) != 1 and _hasOm(sOm, Strng):
            Strng = re.sub(punc + sOm + punc, r'\1' + tOm + r'\2', Strng)
            Strng = re.sub('^' + sOm + punc, tOm + r'\1', Strng)
            Strng = re.sub(punc + sOm + '$', r'\1' + tOm, Strng)
            Strng = re.sub('^' + sOm + '$', tOm, Strng)

        if len(sOm) == 1:
            Strng = Strng.replace(sOm, tOm)

        charPairs = _charPairs(Source, Target, 'IndicIndic')

        #print(Strng)

        # Perform replacement sequentially for each character group
        for x,y in charPairs:
            # print(x,y)
            Strng = Strng.replace(x,y)
            # print(Strng)

        # print(Strng)

        #Strng = Strng.replace(GM.CrunchList('OmMap', Source)[0],GM.CrunchList('OmMap', Target)[0])
        # Apply Fixes on the Output based on the Script

        Strng = CF.FixIndicOutput(Strng, Source, Target)

    elif Source in GM.IndicScripts and Target in GM.LatinScripts:
        #print(Strng)
        Strng = PrP.RemoveJoiners(Strng)
        Strng = CF.ShiftDiacritics(Strng, Source, reverse=True)
        #print(Strng)
        try:
            Strng = getattr(CF,"Fix"+Source)(Strng,reverse=True)
        except AttributeError:
            pass
            #print #"Fix"+Target+" doesn't exist - Reverse"
        #print(Strng)
        sOm, tOm = GM.CrunchList('OmMap', Source)[0],GM.CrunchList('OmMap', Target)[0]

        Strng = Strng.replace(sOm, tOm)

        charPairs = _charPairs(Source, Target, 'IndicLatin')

        # special case just for roman semitic
        if Source == 'RomanSemitic':
            unasp = ['k', 'g', 'c', 'j', 't', 'd', 'p', 'b', 'ɽ', 'ʈ', 'ɖ', 'r']
            charPairsH = [(x, y) for x, y in charPairs if 'ʰ' in x]
            charPairsNotH = [(x, y) for x, y in charPairs if 'ʰ' not in x]
            charPairs = charPairsNotH + charPairsH
            for x, y in charPairs:
                if x in unasp:
                    Strng = re.sub(x + '(?!(ʰ|\u0324))', y, Strng)
                else:
                    Strng = Strng.replace(x,y)
        # for all other transformations
        else:
            # Perform replacement sequentially for each character group
            #print(Strng)
            for x,y in charPairs:
                Strng = Strng.replace(x,y)


        # Remove all intermediate characters and fix Output
        Strng = CF.FixRomanOutput(Strng,Target)

        Strng = CF.VedicSvarsIndicLatin(Strng)

        Strng = CF.PostFixRomanOutput(Strng,Source,Target)

        # Convert Syllabic lR -> l_R Important !!!

    elif Source in GM.SemiticScripts and Target in GM.SemiticScripts:
        try:
            Strng = getattr(CF,"Fix"+Source.replace('-', '_'))(Strng,Source,reverse=True)
        except AttributeError:
            pass

        tr = gimeltra.Transliterator()

        if Source == 'Ugar':
            Strng = Strng.replace('𐎟', ' ') # reverse ugaritic word separator

        #print(Strng)
        Strng = tr.tr(Strng, sc=Source, to_sc=Target)
        #print(Strng)

        # Apply Fixes on the Output based on the Script
        Strng = CF.FixSemiticOutput(Strng, Source, Target)

    elif Source in (GM.IndicScripts + GM.LatinScripts) and Target in GM.SemiticScripts:
        tr = gimeltra.Transliterator()

        Strng = convertScript(Strng, Source, "RomanSemitic")

        # print("The string is", Strng)

        #print(Strng)

        Strng = Strng.replace('QQ', '').replace('mQ', '') ## avoiding Q, mQ for Urdu to Semitic : Check why

        # remove gemination for every script except......
        ## Add all scripts with gemination sign here or vowel killer here
        ## Syriac doesn't show gemination hence not added below
        if 'Arab' not in Target and 'Hebr' not in Target and 'Latn' not in Target:
            Strng = re.sub('(.)' + '\u033D' + r'\1', r'\1', Strng)

        Strng = PP.FixSemiticRoman(Strng, Target)

        # for vocalized scripts
        # insert explicit 'a'
        # RomanSemitic is mapped as an Indic script : So no explicit a is added
        # hence /a/ is added explicitly
        if 'Arab' in Target or Target in ['Hebr', 'Syre', 'Syrj', 'Syrn', 'Thaa']:
            Strng = PP.insertARomanSemitic(Strng)

        # remove Virama
        # Strng = Strng.replace('×', '')

        Strng = tr.tr(Strng, sc='Latn', to_sc=Target)

        # Apply Fixes on the Output based on the Script
        Strng = CF.FixSemiticOutput(Strng, Source, Target)

    elif Source in GM.SemiticScripts and Target in (GM.IndicScripts + GM.LatinScripts):
        try:
            Strng = getattr(CF,"Fix"+Source.replace('-', '_'))(Strng,Source,reverse=True)
        except AttributeError:
            pass

        tr = gimeltra.Transliterator()

        Strng = tr.tr(Strng, sc=Source, to_sc='Latn')
        #print(Strng)
        Strng = CF.FixSemiticOutput(Strng, Source, Target) ## generic fixes
        #print(Strng)
        Strng = PrP.FixSemiticRoman(Strng, Source) ## Specific fixes
        #print(Strng)

        Strng = convertScript(Strng, 'RomanSemitic', Target)

        if Source == 'Ugar':
            Strng = Strng.replace('𐎟', ' ') # reverse ugaritic word separator

    #print(Strng)

    Strng = PP.default(Strng)

    #print(Strng)

    return Strng