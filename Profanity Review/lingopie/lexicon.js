/*
 * Built-in French profanity lexicon.
 * Based on the PROFANITY_TERMS / SEXUAL_CONTEXT_TERMS lists of the VTT FR tool
 * (vttfr/french.py), extended for spoken and new-generation French.
 *
 * Each entry: [forms, category, severity, flags, note]
 *   forms    "a|b|c"  - every spelling/inflection to match (whole words only)
 *   category swear | insult | sexual | slur | verlan | abbrev | sacre | anglicism | context
 *   severity high | medium | low   (context entries are always "check")
 *   flags    v = also match the conjugations of the "-er" verbs listed
 *            p = also match the plural (+s) of single words
 *            n = accents must match exactly (no accent-insensitive match)
 *            k = "baiser" kiss exception ("un baiser" is a kiss, not the verb)
 *   note     shown to the reviewer
 */
(function (root) {
  "use strict";

  const LEXICON = [
    // ------------------------------------------------------------ swearing
    ["putain", "swear", "high", "p", "Usually censored in subtitles (P..ain / P**ain)"],
    ["putain de merde|putain de bordel|bordel de merde|bon dieu de merde|nom de dieu de merde", "swear", "high", "", ""],
    ["merde|merdique|merdeux|merdeuse|merdier|merdouille", "swear", "medium", "p", ""],
    ["bordel", "swear", "medium", "p", "Also 'brothel'"],
    ["nom de dieu|sacré nom de dieu", "swear", "medium", "", "Blasphemous oath"],
    ["chier", "swear", "medium", "v", ""],
    ["fait chier|fais chier|faire chier|font chier|faites chier|se faire chier|va chier|allez chier|me fait chier|me fais chier|fais pas chier", "swear", "high", "", ""],
    ["pisser", "swear", "low", "v", "Vulgar-familiar (to piss)"],
    ["chiant|chiante|chieur|chieuse|chiotte|chiasse", "swear", "medium", "p", ""],
    ["emmerder|démerder", "swear", "medium", "v", ""],
    ["emmerdeur|emmerdeuse|emmerdement|emmerdant|emmerdante|démerde", "swear", "medium", "p", ""],
    ["foutre|fout|foutez|foutent|foutais|foutait|foutaient|foutrai|foutra|foutu|foutue|foutus|foutues|foutoir", "swear", "medium", "", "Vulgar verb 'foutre'"],
    ["je m'en fous|je m'en fou|tu t'en fous|on s'en fout|il s'en fout|elle s'en fout|s'en foutre|rien à foutre|j'en ai rien à foutre|qu'est-ce que tu fous|tu fous quoi|fous le camp|foutez le camp|fous-moi la paix|foutez-moi la paix|tu te fous de moi|foutage de gueule|je fous|tu fous|te fous|me fous|se fous|se fout|vous foutez|se foutent", "swear", "medium", "", ""],
    ["de ma gueule|de ta gueule|de sa gueule|de notre gueule|de votre gueule|de leur gueule|de nos gueules|de vos gueules|de leurs gueules|ma gueule", "swear", "medium", "", "Vulgar 'gueule' (face / mouth)"],
    ["rien à branler|j'en ai rien à branler|rien à battre|j'en ai rien à cirer", "swear", "medium", "", ""],

    // ------------------------------------------------------------ insults
    ["connard|connarde|connasse|grognasse", "insult", "high", "p", ""],
    ["con|conne", "insult", "medium", "p", "Also 'à la con' (= crappy)"],
    ["pauvre con|gros con|sale con|petit con|espèce de con|tête de con|ducon", "insult", "high", "", ""],
    ["connerie", "insult", "medium", "p", ""],
    ["salope|salopard|salaud|salopiaud", "insult", "high", "p", ""],
    ["enculé|enculée", "insult", "high", "p", ""],
    ["enfoiré|enfoirée|raclure|sous-merde", "insult", "high", "p", ""],
    ["espèce d'enflure|sale enflure|quelle enflure|cette enflure|ces enflures|bande d'enflures", "insult", "high", "", "'une enflure' alone is also a swelling"],
    ["pute|pétasse|pouffiasse|tchoin", "insult", "high", "p", ""],
    ["fils de pute|fille de pute|fils de chienne|fils de chien|ta mère la pute", "insult", "high", "", ""],
    ["trou du cul|trou de cul|trouduc|trou de balle", "insult", "high", "", ""],
    ["tête de nœud|tête de noeud|face de rat|sale chien|sale chienne", "insult", "medium", "", ""],
    ["ta gueule|ferme ta gueule|fermez vos gueules|vos gueules|ta grande gueule", "insult", "high", "", ""],
    ["casser la gueule|péter la gueule|pète la gueule|défoncer la gueule|ta sale gueule|sale gueule", "insult", "medium", "", ""],
    ["va te faire foutre|allez vous faire foutre|va te faire enculer|allez vous faire enculer|va te faire voir|va crever|va mourir", "insult", "high", "", ""],
    ["nique ta mère|nique sa mère|niquer ta mère|niquer sa mère|nique ta race|nique sa race|nique ta reum|ta race|enculé de ta race", "insult", "high", "", ""],
    ["bâtard|bâtarde|batard|batarde|tarba", "insult", "medium", "p", "Also 'illegitimate child'"],
    ["garce|catin|putassier|putassière|michto|cassos", "insult", "medium", "p", ""],
    ["espèce d'ordure|sale ordure|petite ordure|quelle ordure|t'es une ordure|c'est une ordure|bande d'ordures|espèce de fumier|sale fumier|petit fumier|quel fumier|t'es un fumier|c'est un fumier|bande de fumiers|espèce de charogne|sale charogne|vieille charogne|t'es une charogne|espèce de pourriture|sale pourriture|t'es une pourriture|bande de pourritures", "insult", "medium", "", "Insult only when aimed at someone (ordure, fumier, charogne, pourriture are also rubbish, manure, carrion, rot)"],
    ["branleur|branleuse", "insult", "medium", "p", ""],
    ["couillon|couillonne|gogol|golmon", "insult", "medium", "p", ""],
    ["crétin|crétine|abruti|abrutie|débile|imbécile|idiot|idiote|teubé", "insult", "low", "p", "Mild insult"],
    ["demeuré|demeurée", "insult", "low", "pn", "Mild insult - without accent 'demeure' is a home / 'remains'"],
    ["taré|tarée", "insult", "low", "pn", "Mild insult"],
    ["bouffon|bouffonne|baltringue|tocard|tocarde|toquard|naze|nase|boloss|bolos|bolosse", "insult", "low", "p", "Mild / familiar insult"],

    // ------------------------------------------------------------ sexual / vulgar
    ["niquer|enculer|branler", "sexual", "high", "v", ""],
    ["se branler|branlette|turlutte|suceuse|suce ma bite|suce-moi", "sexual", "high", "p", ""],
    ["bite|zob|zgeg|zboub|teub|chibre|braquemart|zebi|zeub", "sexual", "high", "p", ""],
    ["couille|burne|rouston|roubignole", "sexual", "medium", "p", ""],
    ["cul|fion", "sexual", "medium", "p", "Also in fixed phrases (cul sec)"],
    ["schneck|schnek|teuch|foufoune|foufounette|foune", "sexual", "high", "p", ""],
    ["nichon|nibard|loche", "sexual", "medium", "p", ""],
    ["partouze|partouzer|gode|godemiché|baisable|mal baisé|mal baisée", "sexual", "high", "p", ""],
    ["va te faire baiser|on s'est fait baiser|je l'ai niquée|je vais te niquer", "sexual", "high", "", ""],

    // ------------------------------------------------------------ verlan / new generation
    ["ken|kène|kèn|kenne|kenné|kennée|kenner", "verlan", "high", "c", "Verlan of 'niquer' (to fuck) - the name Ken mid-sentence is skipped"],
    ["tepu|lopsa|tassepé", "verlan", "high", "p", "Verlan of pute / salope / pétasse"],

    // ------------------------------------------------------------ slurs (always reviewed)
    ["pédé|pd|tarlouze|tafiole|fiotte|gouine|travelo", "slur", "high", "p", "Homophobic / transphobic slur"],
    ["p.d|p.d.", "slur", "high", "", "PD (pédé) written with dots: homophobic slur"],
    ["bougnoule|bicot|youpin|youpine|youtre|chinetoque|niakoué|négro|nègre|négresse|bamboula", "slur", "high", "p", "Racist slur"],
    ["boche|rital|polack|mongolien", "slur", "medium", "p", "Ethnic / ableist slur"],

    // ------------------------------------------------------------ written abbreviations
    ["ntm|fdp|tg|ftg|ptn|vtff|bz", "abbrev", "high", "", "Written abbreviation of a swear word"],
    ["osef|mrd", "abbrev", "low", "", "Written abbreviation"],

    // ------------------------------------------------------------ Québec sacres
    ["tabarnak|tabarnaque|tabarouette|câlisse|calisse|crisse|ostie|osti|estie|esti|sacrament|viarge|calvince", "sacre", "medium", "p", "Québec swear (sacre)"],
    ["câlice", "sacre", "medium", "pn", "Québec swear (sacre) - without the accent 'calice' is a chalice"],

    // ------------------------------------------------------------ anglicisms used in French speech
    ["fuck|fucking|motherfucker|fucker|bitch|shit|wtf", "anglicism", "high", "p", "English swear word used in French dialogue"],

    // ------------------------------------------------------------ check in context (innocent meaning exists)
    ["baiser|baisers", "context", "check", "vk", "Verb 'baiser' = to fuck; 'un baiser' (a kiss) is skipped"],
    ["chatte", "context", "check", "p", "Also 'female cat'"],
    ["queue", "context", "check", "p", "Also 'tail' / 'queue'"],
    ["pipe", "context", "check", "p", "Also 'tobacco pipe'"],
    ["sucer|bander", "context", "check", "v", "Check sexual meaning"],
    ["gland|minou|capote|gâterie|moule|pine|gaule|trique", "context", "check", "p", "Check sexual meaning"],
    ["jouir|jouis|jouit|joui|jouissent", "context", "check", "", "Check sexual meaning"],
    ["se taper|tirer un coup|s'envoyer en l'air|prendre son pied", "context", "check", "", "Check sexual meaning"],
    ["chienne|morue|traînée|trainée", "context", "check", "p", "Insult for a woman, or literal (dog, cod, trail)"],
    ["tapette|pédale|raton|bridé|bridée|macaque", "context", "check", "p", "Possible slur, or literal meaning"],
    ["ta mère", "context", "check", "", "Possible insult ('ta mère !')"],
    ["tabernacle|calice|hostie|calvaire|sacrement|ciboire", "context", "check", "p", "Québec sacre, or religious word"],
    ["crève|crevard|crevure", "context", "check", "p", "Check: insult or literal"],
    ["mongol|mongole|attardé|attardée", "context", "check", "p", "Ableist insult, or literal meaning"]
  ];

  // Words before "baiser(s)" that make it the noun "a kiss" (from french.py)
  const KISS_BEFORE = ["un", "du", "ce", "mon", "ton", "son", "leur", "doux",
    "tendre", "premier", "dernier", "petit", "gros", "long", "chaste", "d'un", "au",
    "quel", "seul", "des", "ces", "mes", "tes", "ses", "leurs", "mille",
    "gros", "bons", "plein", "de", "tendres", "doux"];

  const CATEGORIES = {
    swear:     { label: "Swearing",            fr: "Juron" },
    insult:    { label: "Insult",              fr: "Insulte" },
    sexual:    { label: "Sexual / vulgar",     fr: "Vulgarité sexuelle" },
    slur:      { label: "Slur",                fr: "Injure discriminatoire" },
    verlan:    { label: "Verlan / new slang",  fr: "Verlan / argot jeune" },
    abbrev:    { label: "Abbreviation",        fr: "Abréviation" },
    sacre:     { label: "Québec sacre",        fr: "Sacre québécois" },
    anglicism: { label: "English swear word",  fr: "Anglicisme vulgaire" },
    slang:     { label: "New slang",           fr: "Argot récent" },
    regional:  { label: "Regional slang",      fr: "Juron régional" },
    religious: { label: "Religious oath",      fr: "Juron religieux" },
    euphemism: { label: "Euphemism",           fr: "Euphémisme / juron adouci" },
    drugs:     { label: "Drugs",               fr: "Drogue" },
    violence:  { label: "Violence",            fr: "Violence" },
    context:   { label: "Check in context",    fr: "À vérifier en contexte" },
    censor:    { label: "Censored swear word", fr: "Juron censuré" },
    custom:    { label: "Custom",              fr: "Ajout personnel" }
  };

  const SEVERITIES = {
    high:   { label: "Strong",  rank: 3 },
    medium: { label: "Medium",  rank: 2 },
    low:    { label: "Mild",    rank: 1 },
    check:  { label: "Check",   rank: 0 }
  };

  // Never flagged, even when a listed form or a wildcard would match (innocent look-alikes)
  const NEVER = ["branlant", "branlante", "branlants", "branlantes", "gerbera", "gerberas", "bobettes", "bobette",
    "enflure", "enflures", "fumier", "fumiers", "ordure", "ordures"];

  root.LPFR_LEXICON = { LEXICON, KISS_BEFORE, CATEGORIES, SEVERITIES, NEVER };
  if (typeof module !== "undefined" && module.exports) module.exports = root.LPFR_LEXICON;
})(typeof self !== "undefined" ? self : globalThis);
