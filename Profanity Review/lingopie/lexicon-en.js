/*
 * Built-in ENGLISH profanity lexicon, for the English translated subtitles.
 * Same format as lexicon.js: [forms, category, severity, flags, note]
 *   flags  v = verb forms (-s/-es, -ed, -ing, -in, -in', -er, -ers; consonant doubled: shit -> shitting)
 *          p = plural (-s, -es, -ies)
 *          n = exact accents (unused in English)
 *          c = a capitalised form in mid-sentence is a name: skip it ("Dick", "Willy")
 *          *  inside a form = any letters ("*shit" = bullshit, horseshit, apeshit…)
 * Covers US, UK, Irish and Australian usage, internet abbreviations and
 * minced oaths that translators use to soften French swearing.
 */
(function (root) {
  "use strict";
  const LEXICON = [
    // ------------------------------------------------------------ swearing: fuck
    ["fuck", "swear", "high", "v", ""],
    ["fuckery|fuckwit|fuckhead|fuckface|fucktard|fuckboy|fuckup|fuck-up|fucknut|fuckton|fuckwad|clusterfuck|motherfucker|motherfucking|motherfuckin|motherfuckin'|mothafucka|muthafucka|mofo|unfuckable|fuckable", "swear", "high", "p", ""],
    ["fuck off|fuck you|fuck me|fuck it|fuck this|fuck that|fuck him|fuck her|fuck them|go fuck yourself|what the fuck|who the fuck|where the fuck|how the fuck|why the fuck|the fuck|for fuck's sake|fuck's sake|shut the fuck up|get the fuck out|fucking hell|holy fuck|fuck all|give a fuck|don't give a fuck|fucked up|fuck up|fuck around|fuck buddy", "swear", "high", "", ""],
    // ------------------------------------------------------------ swearing: shit, piss, crap, damn, hell
    ["shit", "swear", "medium", "v", ""],
    ["shite|shitty|shithead|shithole|shitshow|shitload|shitface|shitfaced|shitbag|shitstorm|shitless|shitter|*shit", "swear", "medium", "p", "Includes bullshit, horseshit, apeshit, batshit, dipshit, jackshit…"],
    ["holy shit|no shit|piece of shit|eat shit|tough shit|shit happens|shit-faced|full of shit|scared shitless|give a shit|don't give a shit|shit yourself|bs", "swear", "medium", "", ""],
    ["piss", "swear", "medium", "v", ""],
    ["piss off|pissed off|pisshead|piss-take|taking the piss|take the piss|pissant|piss-poor|piss artist", "swear", "medium", "", ""],
    ["crap|crappy|crapload|crapper", "swear", "low", "p", "Mild"],
    ["piece of crap|load of crap|holy crap", "swear", "low", "", "Mild"],
    ["damn|dammit|damnit|damn it|damned", "swear", "low", "", "Mild"],
    ["what the hell|who the hell|where the hell|why the hell|how the hell|the hell|go to hell|hell no|bloody hell|like hell|to hell with|hell of a", "swear", "low", "", "Mild ('hell')"],
    ["sucks|that sucks|this sucks|it sucks|you suck|suck it", "swear", "low", "", "Mild slang"],
    ["frigging|friggin|friggin'|frickin|frickin'|fricking|freaking|effing|eff off|eff you|f-ing|f-word|feck|fecking|feckin", "swear", "low", "", "Minced oath (softened swear word)"],
    // ------------------------------------------------------------ religious oaths
    ["goddamn|goddamned|goddammit|goddamnit|god damn|god damn it|god dammit|jesus fucking christ|jesus h christ|for christ's sake|christ almighty", "religious", "medium", "", "Blasphemous oath"],
    // ------------------------------------------------------------ insults
    ["asshole|arsehole|asshat|assface|asswipe|asswad|dumbass|jackass|smartass|fatass|lardass|hardass|candyass|kiss-ass|ass-kisser|ass-kissing|half-assed|bad-ass", "insult", "medium", "p", ""],
    ["ass|arse", "insult", "medium", "p", "Vulgar (also 'donkey')"],
    ["kiss my ass|kiss my arse|my ass|up your ass|pain in the ass|pain in the arse|kick your ass|kick ass|kick-ass|whoop ass|cover your ass|get your ass|move your ass|haul ass", "insult", "medium", "", ""],
    ["badass|badasses", "insult", "low", "", "Mild"],
    ["bitch", "insult", "high", "v", "Also 'female dog'"],
    ["bitchy|bitchass|bitch-ass|son of a bitch|sonofabitch|sons of bitches", "insult", "high", "", ""],
    ["bastard|bastards", "insult", "medium", "", "Also 'illegitimate child'"],
    ["cunt", "insult", "high", "p", "Strongest English insult"],
    ["cunty|cunting", "insult", "high", "", ""],
    ["twat|wanker|tosser|bellend|knobhead|knobend|dickhead|dickface|dickwad|dickweed|dickbag|cocksucker|cockhead|douchebag|douche|scumbag|shitstain|turd|prick", "insult", "high", "p", ""],
    ["dick", "insult", "medium", "pc", "Vulgar - also the name Dick (capitalised names are skipped)", ["spotted", "moby", "philip k", "van dyke", "tracy"]],
    ["dick move|dickish|dickhead move|don't be a dick", "insult", "medium", "", ""],
    ["slut|whore|skank|thot|slag|slapper|hussy", "insult", "high", "p", "Sexist insult"],
    ["slutty|whorish|skanky", "insult", "high", "", "Sexist insult"],
    ["scum|lowlife|sleazebag|sleazeball|scumbucket|dirtbag", "insult", "low", "p", "Mild insult"],
    ["you creep|such a creep|what a creep|little creep|total creep", "insult", "low", "", "Mild insult ('creep' alone is also a verb)"],
    ["idiot|moron|imbecile|cretin|halfwit|nitwit|dimwit|dumbo|numbskull|bonehead|meathead|airhead|dumbhead|dumb fuck|dumbfuck", "insult", "low", "p", "Mild insult"],
    ["git|prat|pillock|plonker|wazzock|muppet|numpty|bampot|minger|munter|tosspot", "regional", "low", "p", "British / Irish insult"],
    ["bollocks|bollox|bugger|buggered|buggery|bugger off|sod off|sodding|arsed|can't be arsed|bloody hell|taking the mick", "regional", "medium", "", "British / Irish swearing"],
    ["wank|wanking|wanked|wanky", "regional", "high", "", "British: masturbate"],
    ["loser|sucker|you jerk|what a jerk|such a jerk|jerks", "insult", "low", "p", "Mild insult"],
    ["screw you|screw off|screw it|screw this|up yours|bite me|blow me|suck my dick|suck my cock|suck my balls|drop dead|get stuffed", "insult", "medium", "", "", ["gorgeous", "beautiful", "stunning", "drop-dead gorgeous"]],
    // ------------------------------------------------------------ sexual / vulgar
    ["cock|cocks", "sexual", "high", "", "Also 'rooster'", ["doodle", "a-doodle-doo", "rooster", "hen", "hens", "crow", "crowed", "crows", "crowing", "weathercock", "cock-a-leekie", "farmyard"]],
    ["pussy|pussies", "sexual", "high", "", "Also 'cat'; also an insult (coward)", ["willow", "riot", "cat", "kitty", "puss in boots"]],
    ["tits|titties|titty|boobs|boobies|knockers|jugs", "sexual", "medium", "", ""],
    ["cum|cumming|cumshot|jizz|spunk|splooge", "sexual", "high", "", "'cum' also in 'cum laude'", ["laude", "magna", "summa", "cum laude", "cum grano"]],
    ["blowjob|blow job|handjob|hand job|rimjob|rim job|deepthroat", "sexual", "high", "p", ""],
    ["jerk off|jerking off|jerked off|jack off|jacking off|beat off|whack off|fap|fapping|rub one out", "sexual", "high", "", ""],
    ["boner|hard-on|horny|horndog|nympho|milf|dilf|porn|porno|dildo|butt plug|buttplug|fleshlight|hooker", "sexual", "medium", "p", ""],
    ["butthole|buttfuck|butt-fuck|ass-fuck|assfuck|anal sex|rimming", "sexual", "high", "", ""],
    ["coochie|cooch|minge|clunge|vag", "sexual", "high", "", ""],
    ["schlong|pecker|todger", "sexual", "medium", "c", "Slang for penis"],
    ["dong|wang|willy|johnson", "context", "check", "c", "Slang for penis, or a name (Johnson, Wang, Willy)"],
    ["fuck buddy|friends with benefits|booty call|one-night stand|get laid|got laid|getting laid|shag|shagging|shagged|bonk|bonking|hump|humping", "sexual", "medium", "", ""],
    ["pimp|pimping|ho|hoe|hoes", "sexual", "medium", "", "'hoe' also garden tool, 'ho ho ho'", ["ho", "hum", "chi minh", "westward", "garden", "rake", "weeding", "land ho"]],
    // ------------------------------------------------------------ slurs (always reviewed)
    ["nigger|niggers|nigga|niggas|niggah|negro|negroes|coon|coons|jigaboo|porch monkey|sambo", "slur", "high", "", "Racist slur (also when used as in-group slang)"],
    ["spic|spics|wetback|wetbacks|beaner|beaners|chink|chinks|gook|gooks|jap|japs|kike|kikes|yid|raghead|towelhead|sand nigger|camel jockey|paki|pakis|wop|wops|dago|dagos|gringo|honky|honkies|white trash|redskin|injun|gyppo|gypo|pikey", "slur", "high", "", "Ethnic / racist slur", ["tonk", "tonks"]],
    ["faggot|faggots|fag|fags|dyke|dykes|tranny|trannies|shemale|homo|homos|poof|poofter|poofs|queer|lesbo|lezzie|batty boy", "slur", "high", "", "Homophobic / transphobic slur ('queer' is also reclaimed)", ["sapiens", "erectus", "habilis", "neanderthalensis", "economicus"]],
    ["retard|retards|retarded|tard|spaz|spastic|mong|mongoloid", "slur", "high", "", "Ableist slur"],
    // ------------------------------------------------------------ new generation / internet slang
    ["simp|incel|cuck|cucked|cuckold|side hoe|bussy|gyatt", "slang", "medium", "", "New-generation slang insult"],
    ["karen|karens", "context", "check", "c", "Insult for an entitled woman, or the name Karen"],
    // ------------------------------------------------------------ written abbreviations
    ["wtf|stfu|gtfo|fml|lmfao|omfg|mf|mfs|mfer|ffs|af|asf|bj|mofo", "abbrev", "medium", "", "Written abbreviation of a swear word"],
    // ------------------------------------------------------------ check in context (innocent meaning exists)
    ["hell", "context", "check", "", "Swear word, or the place"],
    ["balls|nuts|ballsy|nutsack", "context", "check", "", "Testicles, or literal (balls, nuts)"],
    ["screw|screwed|screwing|screws", "context", "check", "", "Sex / cheat, or the tool"],
    ["bang|banged|banging|bangs", "context", "check", "", "Sex, or a noise"],
    ["tit|tits up", "context", "check", "", "Breast, or the bird"],
    ["suck|sucked|sucking", "context", "check", "", "Possible sexual meaning"],
    ["fanny|snatch|muff|beaver|knob|knobs|tramp|cracker|crackers|cripple|bloody", "context", "check", "", "Vulgar / insulting, or literal (door knob, beaver, crackers, a bloody nose…)"],
    ["pig|pigs|cow", "context", "check", "", "Possible insult, or the animal"],
    ["psycho|nutjob|nutcase|freak|weirdo", "context", "check", "", "Possible insult, or neutral meaning"],
    ["jesus|jesus christ|christ|god almighty", "context", "check", "c", "Exclamation at the start of a line, or religious meaning (names mid-sentence are skipped)"],
    ["bum|bums|butt|butts|booty", "context", "check", "", "Mild: bottom (also 'tramp' in UK)"],
    ["kill yourself|kys|go die", "context", "check", "", "Abusive phrase - check context"]
  ];

  // Never flagged, even when a listed form or a wildcard (*shit*, *fuck*) would match
  const NEVER = ["shiitake", "shiitakes", "shitake", "shitakes", "shittim", "mishit", "mishits", "mishitting", "craps", "niggardly", "niggard",
    "loonie", "loonies", "scunthorpe", "penistone", "cockburn", "cockfosters", "hancock", "peacock", "peacocks", "woodcock", "shuttlecock",
    "cocktail", "cocktails", "cockpit", "cockroach", "cockerel", "dickens", "dickinson", "titmouse", "titanic", "bassist", "assassin",
    "hobnob", "hob-nob", "hobnobs", "spic and span", "spick and span", "honky-tonk", "honky tonk"];

  root.LPFR_LEXICON_EN = { LEXICON, KISS_BEFORE: [], NEVER };
  if (typeof module !== "undefined" && module.exports) module.exports = root.LPFR_LEXICON_EN;
})(typeof self !== "undefined" ? self : globalThis);
