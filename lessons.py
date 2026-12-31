import random, re, string

TABLES = [
    (["what is the capital of {a}?", "{a}'s capital city is called what?", "name the capital city of {a}"], "The capital of {A} is {b}.",
     "albania=Tirana|algeria=Algiers|angola=Luanda|armenia=Yerevan|azerbaijan=Baku|bahrain=Manama|bangladesh=Dhaka|belarus=Minsk|bolivia=Sucre|bosnia and herzegovina=Sarajevo|botswana=Gaborone|bulgaria=Sofia|cambodia=Phnom Penh|cameroon=Yaounde|chad=N'Djamena|chile=Santiago|costa rica=San Jose|croatia=Zagreb|cuba=Havana|cyprus=Nicosia|dominican republic=Santo Domingo|ecuador=Quito|el salvador=San Salvador|estonia=Tallinn|ethiopia=Addis Ababa|fiji=Suva|georgia=Tbilisi|ghana=Accra|guatemala=Guatemala City|haiti=Port-au-Prince|honduras=Tegucigalpa|iran=Tehran|iraq=Baghdad|jamaica=Kingston|jordan=Amman|kazakhstan=Astana|kenya=Nairobi|kuwait=Kuwait City|laos=Vientiane|latvia=Riga|lebanon=Beirut|libya=Tripoli|lithuania=Vilnius|luxembourg=Luxembourg City|madagascar=Antananarivo|malaysia=Kuala Lumpur|mali=Bamako|malta=Valletta|moldova=Chisinau|mongolia=Ulaanbaatar|montenegro=Podgorica|morocco=Rabat|mozambique=Maputo|namibia=Windhoek|nepal=Kathmandu|nicaragua=Managua|nigeria=Abuja|north korea=Pyongyang|north macedonia=Skopje|oman=Muscat|pakistan=Islamabad|panama=Panama City|paraguay=Asuncion|philippines=Manila|qatar=Doha|romania=Bucharest|rwanda=Kigali|saudi arabia=Riyadh|senegal=Dakar|serbia=Belgrade|slovakia=Bratislava|slovenia=Ljubljana|somalia=Mogadishu|sudan=Khartoum|syria=Damascus|taiwan=Taipei|tanzania=Dodoma|tunisia=Tunis|uganda=Kampala|uruguay=Montevideo|uzbekistan=Tashkent|venezuela=Caracas|yemen=Sanaa|zambia=Lusaka|zimbabwe=Harare"),
    (["what currency does {a} use?", "what money do people pay with in {a}?", "name the currency of {a}"], "The currency of {A} is the {b}.",
     "india=rupee|china=yuan|russia=ruble|brazil=real|mexico=peso|south korea=won|switzerland=franc|sweden=krona|norway=krone|denmark=krone|poland=zloty|turkey=lira|israel=shekel|thailand=baht|vietnam=dong|south africa=rand|kenya=shilling|nigeria=naira|indonesia=rupiah|malaysia=ringgit|philippines=peso|hungary=forint|ukraine=hryvnia|saudi arabia=riyal|morocco=dirham|argentina=peso|peru=sol|bangladesh=taka|pakistan=rupee|germany=euro|spain=euro|ireland=euro|australia=dollar|canada=dollar|egypt=pound"),
    (["which continent is {a} in?", "what continent does {a} belong to?", "{a} is part of which continent?"], "{A} is in {b}.",
     "egypt=Africa|kenya=Africa|nigeria=Africa|morocco=Africa|ghana=Africa|ethiopia=Africa|madagascar=Africa|algeria=Africa|china=Asia|india=Asia|japan=Asia|thailand=Asia|vietnam=Asia|iran=Asia|mongolia=Asia|nepal=Asia|saudi arabia=Asia|pakistan=Asia|france=Europe|germany=Europe|spain=Europe|portugal=Europe|poland=Europe|sweden=Europe|greece=Europe|ireland=Europe|austria=Europe|hungary=Europe|brazil=South America|argentina=South America|peru=South America|chile=South America|colombia=South America|bolivia=South America|canada=North America|mexico=North America|cuba=North America|jamaica=North America|guatemala=North America"),
    (["what is the main language spoken in {a}?", "which language do most people speak in {a}?", "what do people speak in {a}?"], "Most people in {A} speak {b}.",
     "mexico=Spanish|argentina=Spanish|colombia=Spanish|austria=German|egypt=Arabic|saudi arabia=Arabic|iraq=Arabic|portugal=Portuguese|angola=Portuguese|iran=Persian|israel=Hebrew|greece=Greek|poland=Polish|sweden=Swedish|norway=Norwegian|denmark=Danish|finland=Finnish|hungary=Hungarian|turkey=Turkish|thailand=Thai|vietnam=Vietnamese|south korea=Korean|russia=Russian|ukraine=Ukrainian|czechia=Czech|romania=Romanian|jamaica=English|new zealand=English|cuba=Spanish|the netherlands=Dutch"),
    (["what is the chemical symbol for {a}?", "which symbol stands for {a} on the periodic table?", "how is {a} written on the periodic table?"], "The chemical symbol for {a} is {b}.",
     "hydrogen=H|helium=He|lithium=Li|carbon=C|nitrogen=N|oxygen=O|fluorine=F|neon=Ne|sodium=Na|magnesium=Mg|aluminum=Al|silicon=Si|phosphorus=P|sulfur=S|chlorine=Cl|argon=Ar|potassium=K|calcium=Ca|titanium=Ti|chromium=Cr|manganese=Mn|iron=Fe|cobalt=Co|nickel=Ni|copper=Cu|zinc=Zn|bromine=Br|silver=Ag|tin=Sn|iodine=I|tungsten=W|platinum=Pt|gold=Au|mercury=Hg|lead=Pb|radon=Rn|uranium=U|plutonium=Pu"),
    (["what is the atomic number of {a}?", "how many protons does {a} have?", "which atomic number belongs to {a}?"], "The atomic number of {a} is {b}.",
     "hydrogen=1|helium=2|lithium=3|beryllium=4|boron=5|carbon=6|nitrogen=7|oxygen=8|fluorine=9|neon=10|sodium=11|magnesium=12|aluminum=13|silicon=14|iron=26|gold=79|uranium=92"),
    (["what is a young {a} called?", "what do you call a baby {a}?", "a {a}'s baby has what name?"], "A baby {a} is called a {b}.",
     "cat=kitten|dog=puppy|cow=calf|horse=foal|sheep=lamb|goat=kid|pig=piglet|duck=duckling|goose=gosling|swan=cygnet|deer=fawn|bear=cub|lion=cub|kangaroo=joey|owl=owlet|eagle=eaglet|chicken=chick|rabbit=kit|seal=pup|whale=calf|elephant=calf|butterfly=caterpillar|fox=kit|hedgehog=hoglet|hare=leveret|eel=elver|turkey=poult"),
    (["what kind of animal is a {a}?", "is a {a} a mammal, bird, fish, reptile, amphibian or insect?", "which animal group does a {a} belong to?"], "A {a} is a kind of {b}.",
     "dolphin=mammal|bat=mammal|whale=mammal|otter=mammal|kangaroo=mammal|platypus=mammal|penguin=bird|ostrich=bird|flamingo=bird|parrot=bird|salmon=fish|tuna=fish|seahorse=fish|shark=fish|cobra=reptile|gecko=reptile|crocodile=reptile|turtle=reptile|iguana=reptile|toad=amphibian|newt=amphibian|salamander=amphibian|beetle=insect|wasp=insect|grasshopper=insect|dragonfly=insect|ladybug=insect|cricket=insect"),
    (["who wrote {a}?", "which author wrote {a}?", "{a} was written by whom?"], "{b} wrote {A}.",
     "pride and prejudice=Jane Austen|emma=Jane Austen|oliver twist=Charles Dickens|great expectations=Charles Dickens|a christmas carol=Charles Dickens|frankenstein=Mary Shelley|dracula=Bram Stoker|moby dick=Herman Melville|war and peace=Leo Tolstoy|anna karenina=Leo Tolstoy|crime and punishment=Fyodor Dostoevsky|the odyssey=Homer|the iliad=Homer|don quixote=Miguel de Cervantes|the great gatsby=F. Scott Fitzgerald|animal farm=George Orwell|brave new world=Aldous Huxley|the hobbit=J. R. R. Tolkien|jane eyre=Charlotte Bronte|wuthering heights=Emily Bronte|treasure island=Robert Louis Stevenson|the jungle book=Rudyard Kipling|alice in wonderland=Lewis Carroll|peter pan=J. M. Barrie|the time machine=H. G. Wells|the war of the worlds=H. G. Wells|les miserables=Victor Hugo|the three musketeers=Alexandre Dumas|the metamorphosis=Franz Kafka|the old man and the sea=Ernest Hemingway|the grapes of wrath=John Steinbeck|the catcher in the rye=J. D. Salinger|to kill a mockingbird=Harper Lee|the little prince=Antoine de Saint-Exupery|matilda=Roald Dahl|charlotte's web=E. B. White|fahrenheit 451=Ray Bradbury|dune=Frank Herbert|little women=Louisa May Alcott|the divine comedy=Dante"),
    (["who painted {a}?", "which artist painted {a}?", "{a} is a painting by whom?"], "{b} painted {a}.",
     "the starry night=Vincent van Gogh|the last supper=Leonardo da Vinci|guernica=Pablo Picasso|the scream=Edvard Munch|girl with a pearl earring=Johannes Vermeer|the persistence of memory=Salvador Dali|the kiss=Gustav Klimt|the night watch=Rembrandt|the birth of venus=Sandro Botticelli|american gothic=Grant Wood|water lilies=Claude Monet|the sistine chapel ceiling=Michelangelo|nighthawks=Edward Hopper"),
    (["who composed {a}?", "which composer wrote {a}?", "{a} is the work of which composer?"], "{b} composed {a}.",
     "the four seasons=Antonio Vivaldi|swan lake=Pyotr Tchaikovsky|the nutcracker=Pyotr Tchaikovsky|the magic flute=Wolfgang Mozart|the ninth symphony with ode to joy=Ludwig van Beethoven|the brandenburg concertos=Johann Sebastian Bach|messiah=George Handel|the blue danube=Johann Strauss|the ring cycle=Richard Wagner|carmen=Georges Bizet|aida=Giuseppe Verdi|the planets=Gustav Holst|bolero=Maurice Ravel|clair de lune=Claude Debussy"),
    (["who invented {a}?", "which inventor is known for {a}?", "{a} was invented by whom?"], "{b} is known for inventing {a}.",
     "dynamite=Alfred Nobel|the printing press in europe=Johannes Gutenberg|the world wide web=Tim Berners-Lee|the phonograph=Thomas Edison|the cotton gin=Eli Whitney|the lightning rod=Benjamin Franklin|the braille alphabet=Louis Braille|the first practical radio=Guglielmo Marconi|the electric battery=Alessandro Volta|the mercury thermometer=Daniel Fahrenheit|the safety elevator=Elisha Otis|basketball=James Naismith|the polio vaccine=Jonas Salk|the smallpox vaccine=Edward Jenner|the rubik's cube=Erno Rubik"),
    (["who discovered {a}?", "which scientist is known for {a}?", "{a} was discovered by whom?"], "{b} is known for discovering {a}.",
     "penicillin=Alexander Fleming|radium=Marie Curie|the law of gravity=Isaac Newton|the electron=J. J. Thomson|evolution by natural selection=Charles Darwin|the moons of jupiter=Galileo Galilei|x-rays=Wilhelm Rontgen|the theory of relativity=Albert Einstein|the laws of genetics in peas=Gregor Mendel|the laws of planetary motion=Johannes Kepler|the periodic table=Dmitri Mendeleev"),
    (["in what year did {a}?", "which year did {a}?", "when did {a}?"], "It was in {b}.",
     "world war one begin=1914|world war one end=1918|world war two begin=1939|the berlin wall fall=1989|the french revolution begin=1789|the soviet union break up=1991|the american civil war end=1865|christopher columbus reach the americas=1492|the great fire of london happen=1666|the wright brothers make their first flight=1903|the american declaration of independence get signed=1776|the first iphone come out=2007|the chernobyl disaster happen=1986|the first modern olympic games take place=1896|india become independent=1947|the russian revolution happen=1917|the wall street crash happen=1929|sputnik launch=1957|nelson mandela become president=1994|the battle of hastings happen=1066|the battle of waterloo happen=1815"),
    (["what is the job of the {a} in the body?", "what does the {a} do in your body?", "why do we need the {a}?"], "The {a} {b}.",
     "heart=pumps blood around the body|stomach=breaks down food|brain=controls the body and lets us think|skin=protects the body|liver=cleans the blood and helps digest food|small intestine=absorbs food into the blood|ear=lets us hear and keep our balance|skeleton=supports the body and protects the organs|bladder=stores urine|tongue=lets us taste, eat and speak"),
    (["how many {a}?", "do you know how many {a}?", "tell me how many {a}"], "There are {b}.",
     "seconds are in a minute=60|minutes are in an hour=60|hours are in two days=48|days are in june=30|days are in a normal year=365|days are in a leap year=366|weeks are in a year=52|years are in a decade=10|years are in a century=100|years are in a millennium=1000|centimeters are in a meter=100|meters are in a kilometer=1000|millimeters are in a centimeter=10|grams are in a kilogram=1000|inches are in a foot=12|feet are in a yard=3|ounces are in a pound=16|pints are in a quart=2|quarts are in a gallon=4|things are in a dozen=12|legs does an insect have=6|legs does a lobster have=10|arms does an octopus have=8|strings are on a violin=4|strings are on a standard guitar=6|keys are on a full piano=88|cards are in a deck without jokers=52|squares are on a chess board=64|players does a soccer team have on the field=11|players does a basketball team have on the court=5|players does a baseball team have on the field=9|bones does an adult human have=206|letters are in the english alphabet=26|degrees are in a circle=360|degrees are in a right angle=90|sides does an octagon have=8|sides does a heptagon have=7|faces does a cube have=6|stars are on the american flag=50|stripes are on the american flag=13|rings are in the olympic symbol=5|chambers does a human heart have=4|milk teeth does a child have=20|months have 31 days=7|zeros are in a million=6|quarters are in a dollar=4|bits are in a byte=8"),
    (["which country is {a} in?", "where would you find {a}?", "in what country is {a}?"], "{A} is in {b}.",
     "machu picchu=Peru|the taj mahal=India|the colosseum=Italy|big ben=England|the acropolis=Greece|stonehenge=England|mount fuji=Japan|the statue of liberty=the United States|christ the redeemer=Brazil|the leaning tower of pisa=Italy|the great barrier reef=Australia|petra=Jordan|angkor wat=Cambodia|the sagrada familia=Spain|the louvre=France|the kremlin=Russia|niagara falls's horseshoe falls=Canada|chichen itza=Mexico|the sphinx=Egypt|the brandenburg gate=Germany|the burj khalifa=the United Arab Emirates|table mountain=South Africa|the matterhorn=Switzerland|mount kilimanjaro=Tanzania|the alhambra=Spain|the forbidden city=China|the blue mosque=Turkey|venice=Italy|barcelona=Spain|munich=Germany|mumbai=India|shanghai=China|sydney=Australia|dubai=the United Arab Emirates|toronto=Canada|rio de janeiro=Brazil|casablanca=Morocco|osaka=Japan|krakow=Poland|istanbul=Turkey"),
    (["what do you call a person who {a}?", "what is the job of someone who {a}?", "someone who {a} is called what?"], "A person who {a} is called {b}.",
     "bakes bread=a baker|cuts hair=a barber|flies planes=a pilot|fixes water pipes=a plumber|puts out fires=a firefighter|writes books=an author|takes care of sick animals=a vet|designs buildings=an architect|makes things from wood=a carpenter|sells meat=a butcher|grows crops=a farmer|repairs cars=a mechanic|delivers letters=a mail carrier|studies the weather=a meteorologist|studies rocks=a geologist|studies plants=a botanist|studies animals=a zoologist|studies old ruins and objects=an archaeologist|studies fossils=a paleontologist|studies the mind=a psychologist|sells flowers=a florist|makes clothes=a tailor|sculpts statues=a sculptor|leads an orchestra=a conductor|sells medicine in a pharmacy=a pharmacist|looks after books in a library=a librarian|travels into space=an astronaut|draws maps=a cartographer|makes beer=a brewer|digs for coal=a miner|collects stamps=a philatelist|cannot see=blind"),
    (["what is the opposite of {a}?", "which word means the opposite of {a}?", "give me the opposite of {a}"], "The opposite of {a} is {b}.",
     "up=down|day=night|big=small|fast=slow|old=young|happy=sad|light=dark|open=closed|full=empty|hard=soft|rich=poor|early=late|strong=weak|wet=dry|loud=quiet|thick=thin|near=far|deep=shallow|brave=cowardly|ancient=modern|arrive=leave|begin=end|buy=sell|win=lose|push=pull|remember=forget|accept=refuse|increase=decrease|generous=stingy|expensive=cheap|smooth=rough|sharp=blunt|clean=dirty|heavy=light|tight=loose|true=false|above=below|inside=outside|left=right|north=south|east=west"),
    (["what is the plural of {a}?", "how do you write more than one {a}?", "one {a}, two what?"], "The plural of {a} is {b}.",
     "child=children|mouse=mice|goose=geese|tooth=teeth|foot=feet|man=men|woman=women|person=people|ox=oxen|leaf=leaves|knife=knives|wolf=wolves|life=lives|half=halves|sheep=sheep|deer=deer|cactus=cacti|baby=babies|city=cities|box=boxes|potato=potatoes|hero=heroes|loaf=loaves|shelf=shelves|louse=lice"),
    (["what is the past tense of {a}?", "today i {a}, yesterday i what?", "how do you write {a} in the past?"], "The past tense of {a} is {b}.",
     "go=went|eat=ate|run=ran|see=saw|buy=bought|bring=brought|think=thought|catch=caught|teach=taught|write=wrote|drive=drove|speak=spoke|take=took|give=gave|swim=swam|sing=sang|begin=began|fly=flew|grow=grew|know=knew|throw=threw|draw=drew|sleep=slept|keep=kept|feel=felt|leave=left|lose=lost|find=found|build=built|stand=stood|tell=told|sell=sold|hold=held|fall=fell|break=broke|choose=chose|forget=forgot|wear=wore|ride=rode|hide=hid"),
    (["what is a group of {a} called?", "what do you call many {a} together?", "a group of {a} has what name?"], "A group of {a} is called a {b}.",
     "wolves=pack|lions=pride|fish=school|bees=swarm|geese=gaggle|crows=murder|cows=herd|ants=colony|whales=pod|puppies=litter|sheep=flock|owls=parliament|ships=fleet|monkeys=troop"),
    (["where does a {a} live?", "what is the home of a {a} called?", "a {a} makes its home in what?"], "A {a} lives in a {b}.",
     "bee=hive|bird=nest|rabbit=burrow|spider=web|fox=den|beaver=lodge|horse=stable|pig=sty|lion=den|dog=kennel"),
    (["what does {a} stand for?", "what is {a} short for?", "what do the letters {a} mean?"], "{U} stands for {b}.",
     "nasa=National Aeronautics and Space Administration|dna=deoxyribonucleic acid|usb=Universal Serial Bus|gps=Global Positioning System|html=HyperText Markup Language|css=Cascading Style Sheets|pdf=Portable Document Format|ram=random access memory|atm=automated teller machine|ufo=unidentified flying object|bbc=British Broadcasting Corporation|un=United Nations|eu=European Union|usa=United States of America|uk=United Kingdom|asap=as soon as possible|faq=frequently asked questions|diy=do it yourself|sql=Structured Query Language|url=Uniform Resource Locator|http=HyperText Transfer Protocol|led=light-emitting diode|gpu=graphics processing unit|vip=very important person|json=JavaScript Object Notation|fbi=Federal Bureau of Investigation|who=World Health Organization|api=application programming interface|ai=artificial intelligence"),
    (["what is {a} the study of?", "what do you learn about in {a}?", "someone studying {a} looks at what?"], "{A} is the study of {b}.",
     "biology=living things|geology=rocks and the earth|astronomy=space and stars|botany=plants|zoology=animals|psychology=the mind and behavior|meteorology=the weather|archaeology=ancient people through what they left behind|linguistics=language|ecology=living things and their environment|genetics=genes and heredity|economics=money, trade and resources|paleontology=fossils|entomology=insects|ornithology=birds|cardiology=the heart|dermatology=the skin|neurology=the brain and nerves|oceanography=the oceans|seismology=earthquakes|etymology=the origin of words"),
    (["what number is the roman numeral {a}?", "which number does {a} mean in roman numerals?", "{a} is what number in roman numerals?"], "The Roman numeral {U} is {b}.",
     "iv=4|v=5|vi=6|ix=9|x=10|xii=12|xv=15|xx=20|xl=40|l=50|xc=90|c=100|d=500|m=1000"),
    (["what kind of instrument is a {a}?", "which family of instruments does the {a} belong to?", "is a {a} a string, brass, woodwind or percussion instrument?"], "The {a} is a {b} instrument.",
     "violin=string|cello=string|harp=string|guitar=string|flute=woodwind|clarinet=woodwind|oboe=woodwind|saxophone=woodwind|trumpet=brass|trombone=brass|tuba=brass|drum=percussion|xylophone=percussion|tambourine=percussion|cymbal=percussion"),
]
SINGLES = """which planet is called the red planet?=Mars=Mars is called the Red Planet.
which planet is known for its bright rings?=Saturn=Saturn is known for its bright rings.
which planet is the smallest?=Mercury=Mercury is the smallest planet.
which planet spins on its side?=Uranus=Uranus spins on its side.
which planet is farthest from the sun?=Neptune=Neptune is the farthest planet from the Sun.
which planet is the hottest?=Venus=Venus is the hottest planet.
what galaxy do we live in?=Milky Way=We live in the Milky Way galaxy.
what star is closest to earth?=Sun=The closest star to Earth is the Sun.
what force pulls things toward the ground?=gravity=Gravity pulls things toward the ground.
what is the hardest natural material?=diamond=Diamond is the hardest natural material.
what is the most common gas in the air?=nitrogen=Nitrogen is the most common gas in the air.
what gas do we breathe out?=carbon dioxide=We breathe out carbon dioxide.
what do bees collect from flowers?=nectar|pollen=Bees collect nectar and pollen from flowers.
how do plants make their food?=photosynthesis=Plants make their food by photosynthesis, using sunlight.
what is the green substance in leaves called?=chlorophyll=The green substance in leaves is called chlorophyll.
what is water vapor turning into liquid called?=condensation=Water vapor turning into liquid is called condensation.
what is a liquid turning into gas called?=evaporation=A liquid turning into gas is called evaporation.
what is molten rock under the ground called?=magma=Molten rock under the ground is called magma.
what is molten rock called once it reaches the surface?=lava=Molten rock at the surface is called lava.
what instrument measures temperature?=thermometer=A thermometer measures temperature.
what instrument measures earthquakes?=seismometer|seismograph=A seismometer measures earthquakes.
what tool do you use to see tiny things like cells?=microscope=You use a microscope to see tiny things like cells.
what tool do astronomers use to see far into space?=telescope|telescopes=Astronomers use telescopes to see far into space.
what is the longest bone in the body?=femur=The femur, or thigh bone, is the longest bone in the body.
what is the largest organ of the body?=skin=The skin is the largest organ of the body.
what part of the blood fights germs?=white blood cells=White blood cells fight germs.
what carries oxygen in the blood?=red blood cells|hemoglobin=Red blood cells carry oxygen, using hemoglobin.
which vitamin does sunlight help your skin make?=vitamin d=Sunlight helps your skin make vitamin D.
which vitamin are oranges known for?=vitamin c=Oranges are known for vitamin C.
what is the largest land animal?=elephant=The African elephant is the largest land animal.
what is the tallest animal?=giraffe=The giraffe is the tallest animal.
what is the largest bird?=ostrich=The ostrich is the largest bird.
which bird can fly backwards?=hummingbird=The hummingbird can fly backwards.
what is the slowest mammal?=sloth=The sloth is the slowest mammal.
which animal changes color to blend in?=chameleon=The chameleon is known for changing color.
which mammals can truly fly?=bat|bats=Bats are the only mammals that can truly fly.
what do pandas mostly eat?=bamboo=Pandas mostly eat bamboo.
what do koalas eat?=eucalyptus=Koalas eat eucalyptus leaves.
what is an animal that eats only plants called?=herbivore=An animal that eats only plants is called a herbivore.
what is an animal that eats only meat called?=carnivore=An animal that eats only meat is called a carnivore.
what is an animal that eats both plants and meat called?=omnivore=An animal that eats both plants and meat is called an omnivore.
what is it called when animals sleep through winter?=hibernation=Sleeping through winter is called hibernation.
what is it called when birds fly south for winter?=migration=Birds flying south for winter is called migration.
what is the smallest country in the world?=vatican=Vatican City is the smallest country in the world.
what is the largest island in the world?=greenland=Greenland is the largest island in the world.
what is the largest hot desert?=sahara=The Sahara is the largest hot desert.
what is the driest desert outside the polar regions?=atacama=The Atacama Desert is the driest non-polar desert.
what is the smallest ocean?=arctic=The Arctic Ocean is the smallest ocean.
what is the deepest place in the ocean?=mariana=The Mariana Trench is the deepest place in the ocean.
which sea lies between europe and africa?=mediterranean=The Mediterranean Sea lies between Europe and Africa.
which river runs through london?=thames=The River Thames runs through London.
which river runs through paris?=seine=The Seine runs through Paris.
which river runs through the grand canyon?=colorado=The Colorado River runs through the Grand Canyon.
which mountain range has the highest peaks in the world?=himalaya|himalayas=The Himalayas have the highest peaks in the world.
which mountain range runs along western south america?=andes=The Andes run along western South America.
which canal joins the atlantic and pacific oceans?=panama=The Panama Canal joins the Atlantic and Pacific oceans.
which canal joins the mediterranean and the red sea?=suez=The Suez Canal joins the Mediterranean and the Red Sea.
what is the imaginary line around the middle of the earth?=equator=The equator is the imaginary line around the middle of the Earth.
how long does the earth take to go around the sun?=year|365=The Earth takes one year to go around the Sun.
how long does the earth take to spin once?=day|24=The Earth takes one day, or 24 hours, to spin once.
what causes the tides?=moon=The Moon's gravity is the main cause of the tides.
what do you call a scientist's test of an idea?=experiment=A test of an idea is called an experiment.
who was the first woman in space?=tereshkova=Valentina Tereshkova was the first woman in space.
who was the first human in space?=gagarin=Yuri Gagarin was the first human in space.
who was the first president of the united states?=washington=George Washington was the first president of the United States.
who was the president during the american civil war?=lincoln=Abraham Lincoln was president during the American Civil War.
who was the queen of ancient egypt who loved mark antony?=cleopatra=Cleopatra loved Mark Antony.
who led india to independence through peaceful protest?=gandhi=Mahatma Gandhi led India to independence through peaceful protest.
who gave the i have a dream speech?=martin luther king=Martin Luther King Jr. gave the I Have a Dream speech.
which people used longships and came from scandinavia?=viking|vikings=The Vikings used longships and came from Scandinavia.
which people wrote with hieroglyphs?=egyptian|egyptians=The ancient Egyptians wrote with hieroglyphs.
where were the first olympic games held?=greece=The first Olympic Games were held in Greece.
who is the greek god of the sea?=poseidon=Poseidon is the Greek god of the sea.
who is the king of the greek gods?=zeus=Zeus is the king of the Greek gods.
who is the norse god of thunder?=thor=Thor is the Norse god of thunder.
which greek hero had a weak heel?=achilles=Achilles had a weak heel.
who does juliet love in shakespeare's play?=romeo=Juliet loves Romeo.
which detective lives at 221b baker street?=sherlock holmes|holmes=Sherlock Holmes lives at 221B Baker Street.
what grows from an acorn?=oak=An oak tree grows from an acorn.
what fruit do raisins come from?=grape|grapes=Raisins are dried grapes.
what fruit do prunes come from?=plum|plums=Prunes are dried plums.
what is tofu made from?=soy|soybeans=Tofu is made from soybeans.
what is hummus mainly made from?=chickpea|chickpeas=Hummus is mainly made from chickpeas.
what is guacamole mainly made from?=avocado|avocados=Guacamole is mainly made from avocados.
which country did sushi come from?=japan=Sushi came from Japan.
which country did pizza come from?=italy=Pizza came from Italy.
which country did tacos come from?=mexico=Tacos came from Mexico.
what is the main ingredient of an omelette?=egg|eggs=Eggs are the main ingredient of an omelette.
what makes bread rise?=yeast=Yeast makes bread rise.
what sport uses a shuttlecock?=badminton=Badminton uses a shuttlecock.
what sport is played at wimbledon?=tennis=Tennis is played at Wimbledon.
what sport uses a puck?=hockey|ice hockey=Ice hockey uses a puck.
in which sport do you score a home run?=baseball=You score a home run in baseball.
in which sport do you score a touchdown?=american football|football=You score a touchdown in American football.
how long is a marathon?=26|42=A marathon is about 26.2 miles, or 42.2 kilometers.
which chess piece moves in an l shape?=knight=The knight moves in an L shape.
which chess piece can only move diagonally?=bishop=The bishop can only move diagonally.
what colors make purple?=red and blue|blue and red=Red and blue make purple.
what colors make orange?=red and yellow|yellow and red=Red and yellow make orange.
what is the first color of the rainbow?=red=Red is the first color of the rainbow.
which season has the shortest days?=winter=Winter has the shortest days.
what comes after thursday?=friday=Friday comes after Thursday.
what is the seventh month of the year?=july=July is the seventh month.
what is the tenth month of the year?=october=October is the tenth month.
what is a shape with ten sides called?=decagon=A shape with ten sides is called a decagon.
what is a triangle with three equal sides called?=equilateral=It is called an equilateral triangle.
what is the distance around a circle called?=circumference=The distance around a circle is its circumference.
what is the distance across a circle through the middle called?=diameter=The distance across a circle is its diameter.
what number is pi close to?=3\\.14=Pi is about 3.14.
what is the only even prime number?=2|two=2 is the only even prime number.
what do computers use to store files permanently?=hard drive|ssd|disk|drive|storage=Computers store files on a drive, such as a hard drive or SSD.
which number system do computers use?=binary=Computers use binary, which is ones and zeros.
who is known as the first computer programmer?=ada lovelace|lovelace=Ada Lovelace is known as the first computer programmer.
who created python?=guido van rossum|rossum=Guido van Rossum created Python.
who created linux?=linus torvalds|torvalds=Linus Torvalds created Linux.
which company makes the iphone?=apple=Apple makes the iPhone.
which company makes windows?=microsoft=Microsoft makes Windows.
which company makes the playstation?=sony=Sony makes the PlayStation."""

CODE = """def count_words(s): return len(s.split())|counts the words in a string
def title_words(s): return ' '.join(w[:1].upper() + w[1:] for w in s.split())|makes the first letter of every word uppercase
def remove_vowels(s): return ''.join(c for c in s if c.lower() not in 'aeiou')|removes all vowels from a string
def count_consonants(s): return sum(c.isalpha() and c.lower() not in 'aeiou' for c in s)|counts the consonants in a string
def first_and_last(s): return s[:1] + s[-1:]|returns the first and last characters of a string joined together
def every_other(s): return s[::2]|returns every second character of a string starting with the first
def swap_case(s): return s.swapcase()|swaps uppercase and lowercase letters in a string
def unique_letters(s): return ''.join(sorted(set(s)))|returns the different characters of a string in alphabetical order
def letter_counts(s): return {c: s.count(c) for c in s}|returns a dictionary with how often each character appears in a string
def longest_word_length(s): return max((len(w) for w in s.split()), default=0)|returns the length of the longest word in a string
def reverse_words(s): return ' '.join(s.split()[::-1])|reverses the order of the words in a string
def double_letters(s): return ''.join(c * 2 for c in s)|repeats every character of a string twice
def starts_with_vowel(s): return s[:1].lower() in tuple('aeiou')|returns True if a string starts with a vowel
def has_digit(s): return any(c.isdigit() for c in s)|returns True if a string contains a digit
def middle_removed(s): return s[:1] + s[2:]|removes the second character of a string
def shout(s): return s.upper() + '!'|makes a string uppercase and adds an exclamation mark at the end
def words_longer_than_three(s): return [w for w in s.split() if len(w) > 3]|returns a list of the words in a string that have more than three letters
def acronym(s): return ''.join(w[0].upper() for w in s.split())|returns the first letters of all words in a string in uppercase
def replace_spaces(s): return s.replace(' ', '_')|replaces every space in a string with an underscore
def is_sorted(items): return all(a <= b for a, b in zip(items, items[1:]))|returns True if a list is in increasing order
def product_of_positives(items):\\n    p = 1\\n    for x in items:\\n        if x > 0:\\n            p *= x\\n    return p|multiplies all the positive numbers in a list
def count_even(items): return sum(x % 2 == 0 for x in items)|counts the even numbers in a list
def only_odd(items): return [x for x in items if x % 2]|returns only the odd numbers of a list
def running_total(items):\\n    out, t = [], 0\\n    for x in items:\\n        t += x\\n        out.append(t)\\n    return out|returns the running total of a list of numbers
def spread(items): return max(items) - min(items) if items else 0|returns the difference between the largest and smallest number in a list, or 0 if it is empty
def squares_of(items): return [x * x for x in items]|returns a list with the square of every number in a list
def sort_descending(items): return sorted(items, reverse=True)|sorts a list from largest to smallest
def remove_first(items): return items[1:]|returns a list without its first item
def rotate_left(items): return items[1:] + items[:1]|moves the first item of a list to the end
def neighbors_sum(items): return [a + b for a, b in zip(items, items[1:])]|returns the sums of each pair of neighboring numbers in a list
def halve_all(items): return [x / 2 for x in items]|divides every number in a list by two
def negate_all(items): return [-x for x in items]|changes the sign of every number in a list
def largest_index(items): return items.index(max(items)) if items else -1|returns the position of the largest number in a list, or -1 if it is empty
def smallest_index(items): return items.index(min(items)) if items else -1|returns the position of the smallest number in a list, or -1 if it is empty
def count_positive(items): return sum(x > 0 for x in items)|counts the numbers greater than zero in a list
def has_repeats(items): return len(set(items)) < len(items)|returns True if a list contains the same item more than once
def median_of(items):\\n    s = sorted(items)\\n    n = len(s)\\n    if not n:\\n        return None\\n    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2|returns the median of a list of numbers
def digit_sum(n): return sum(int(d) for d in str(abs(n)))|adds up the digits of a whole number
def count_digits(n): return len(str(abs(n)))|counts the digits of a whole number
def divisors(n): return [d for d in range(1, n + 1) if n % d == 0]|returns a list of all numbers that divide a positive number exactly
def cube(n): return n ** 3|returns a number multiplied by itself three times
def triangle_number(n): return n * (n + 1) // 2|returns the sum of all whole numbers from 1 to n
def even_numbers_up_to(n): return list(range(0, n + 1, 2))|returns a list of the even numbers from 0 to n
def countdown(n): return list(range(n, -1, -1))|returns a list counting down from n to 0
def multiples_of_three(n): return [x for x in range(1, n + 1) if x % 3 == 0]|returns the multiples of three from 1 to n
def is_square(n): return int(n ** 0.5) ** 2 == n|returns True if a whole number is a perfect square
def reverse_digits(n): return int(str(n)[::-1])|returns a positive whole number with its digits reversed
def to_binary(n): return format(n, 'b')|returns a whole number as a string of binary digits
def collatz_steps(n):\\n    steps = 0\\n    while n > 1:\\n        n = n // 2 if n % 2 == 0 else 3 * n + 1\\n        steps += 1\\n    return steps|counts how many Collatz steps a number needs to reach 1
def odd_or_even(n): return 'even' if n % 2 == 0 else 'odd'|returns the string even or odd for a whole number
def seconds_to_minutes(n): return [n // 60, n % 60]|turns a number of seconds into a list of minutes and leftover seconds
def sum_of_squares(n): return sum(i * i for i in range(1, n + 1))|adds up the squares of the numbers from 1 to n
def star_row(n): return '*' * n|returns a string with n stars
def subtract(a, b): return a - b|subtracts the second number from the first
def average_of_two(a, b): return (a + b) / 2|returns the average of two numbers
def bigger(a, b): return a if a > b else b|returns the bigger of two numbers
def remainder(a, b): return a % b|returns the remainder when the first number is divided by the second
def difference(a, b): return abs(a - b)|returns how far apart two numbers are
def numbers_between(a, b): return list(range(min(a, b) + 1, max(a, b)))|returns the whole numbers strictly between two numbers
def rectangle_perimeter(a, b): return 2 * (a + b)|returns the perimeter of a rectangle from its width and height
def both_even(a, b): return a % 2 == 0 and b % 2 == 0|returns True if both numbers are even
def sum_range(a, b): return sum(range(a, b + 1))|adds up all whole numbers from the first number to the second
def is_multiple(a, b): return a % b == 0|returns True if the first number is a multiple of the second
def join_with_dash(a, b): return a + '-' + b|joins two strings with a dash between them
def ends_with(a, b): return a.endswith(b)|returns True if the first string ends with the second
def shared_letters(a, b): return sorted(set(a) & set(b))|returns a sorted list of the letters that appear in both strings
def longer_string(a, b): return a if len(a) >= len(b) else b|returns the longer of two strings, or the first if they are the same length
def same_length(a, b): return len(a) == len(b)|returns True if two strings have the same length
def remove_letter(a, b): return a.replace(b, '')|removes every copy of the second string from the first
def index_of(items, x): return items.index(x) if x in items else -1|returns the position of a value in a list, or -1 if it is missing
def add_to_all(items, x): return [y + x for y in items]|adds a number to every item in a list
def bigger_than(items, x): return [y for y in items if y > x]|returns the items of a list that are greater than a number
def without(items, x): return [y for y in items if y != x]|removes every copy of a value from a list
def first_n(items, x): return items[:x]|returns the first items of a list, as many as the second number says
def in_both(a, b): return [x for x in a if x in b]|returns the items of the first list that are also in the second
def only_in_first(a, b): return [x for x in a if x not in b]|returns the items of the first list that are not in the second
def pair_up(a, b): return [[x, y] for x, y in zip(a, b)]|pairs up the items of two lists as a list of two-item lists
def add_lists(a, b): return [x + y for x, y in zip(a, b)]|adds two lists together item by item
def merge_sorted(a, b): return sorted(a + b)|merges two lists into one sorted list
def repeat_with_space(s, n): return ' '.join([s] * n)|repeats a string n times with spaces in between
def pad_with_zeros(s, n): return s.rjust(n, '0')|adds zeros to the front of a string until it has at least n characters
def sum_three(a, b, c): return a + b + c|adds three numbers
def middle_value(a, b, c): return sorted([a, b, c])[1]|returns the middle one of three numbers
def all_equal(a, b, c): return a == b == c|returns True if three numbers are all the same
def is_triangle(a, b, c): return a + b > c and a + c > b and b + c > a|returns True if three side lengths can make a triangle
def box_volume(a, b, c): return a * b * c|returns the volume of a box from its three side lengths
def smallest_of_three(a, b, c): return min(a, b, c)|returns the smallest of three numbers"""


def an(text):
    return re.sub(r"\b([Aa]) (?=[aeiou])", r"\1n ", text)


def table_facts():
    out = []
    for asks, answer, rows in TABLES:
        for row in rows.split("|"):
            a, b = row.split("=")
            upper = string.capwords(a)
            key = re.sub(r"^(a|an|the) ", "", b.lower())
            text = answer.format(a=a, b=b, A=upper, U=a.upper())
            out.append(([an(q.format(a=a)) for q in asks], re.escape(key), an(text[0].upper() + text[1:])))
    for line in SINGLES.split("\n"):
        q, key, text = line.split("=")
        out.append(([q], key.lower(), text))
    return out


def new_code():
    for row in CODE.split("\n"):
        code, what = row.replace("\\n", "\n").rsplit("|", 1)
        head, _, body = code.partition(": return ")
        if body:
            code = f"{head}:\n    return {body}"
        yield {"instruction": f"Write a Python function that {what}", "input": "", "output": code}


def code_checks():
    from practice import INPUTS
    kinds = {"s": 1, "items": 2, "n": 0, "items, x": 6, "s, n": 8, "a, b, c": 9}
    for d in new_code():
        name, args = re.search(r"def (\w+)\((.*?)\)", d["output"]).groups()
        kind = kinds.get(args) if args != "a, b" else 5 if "string" in d["instruction"] else 7 if "list" in d["instruction"] else 4
        ns, tests = {}, []
        exec(d["output"], ns)
        for values in INPUTS[kind]:
            try:
                tests.append([list(values), ns[name](*values)])
            except (ValueError, ZeroDivisionError, IndexError):
                pass
        yield f"{d['instruction']}. Call the function {name}.", name, tests, d["output"]


def stories(n, seed=0):
    r, out = random.Random(seed), []
    names = "Omar Ruby Felix Clara Jonas Priya Kenji Marta Diego Elsa Yusuf Freya Pablo Greta Amir Lena Oscar Tara Ivan Noor".split()
    things = "kite scarf backpack notebook lunchbox drum umbrella skateboard teapot lantern puzzle guitar".split()
    colors = "blue green yellow purple orange black white pink silver brown".split()
    places = "library park beach museum market station garden kitchen attic garage".split()
    foods = "soup pancakes noodles salad pie sandwiches curry muffins".split()
    pets = "parrot hamster rabbit turtle goat pony lizard".split()
    feelings = [("proud", "won the race"), ("nervous", "had a big exam"), ("excited", "were going on a trip"), ("angry", "had their bike stolen"), ("lonely", "moved to a new town"), ("scared", "heard a loud noise at night"), ("tired", "worked all night")]
    whys = [("bought candles", "the power had gone out", "the power"), ("wore gloves", "it was freezing outside", "freezing"), ("took a taxi", "the bus was late", "bus"), ("called a doctor", "the baby had a fever", "fever"), ("closed the window", "the street was noisy", "noisy"), ("went to bed early", "the flight left at dawn", "flight"), ("carried a bucket", "the roof was leaking", "leaking")]
    for _ in range(n):
        a, b, c = r.sample(names, 3)
        t, u = r.sample(things, 2)
        x, y = r.sample(colors, 2)
        p, w = r.sample(places, 2)
        f, m, k = r.choice(foods), r.randint(2, 9), r.randint(2, 9)
        kind = r.randrange(9)
        if kind == 0:
            who, what, col = r.choice([(a, t, x), (b, u, y)])
            out.append((f"{a} has a {x} {t}. {b} has a {y} {u}. what color is {who}'s {what}?", f"{who}'s {what} is {col}."))
        elif kind == 1:
            out.append((f"{a} left the {t} at the {p}, and then met {b} at the {w}. where is the {t}?", f"The {t} is at the {p}."))
        elif kind == 2:
            did, why, _ = r.choice(whys)
            out.append((f"{a} {did} because {why}. why did {a} do that?" if r.random() < 0.5 else f"{why}, so {a} {did}. what was the reason?", f"Because {why}."))
        elif kind == 3:
            how, why = r.choice(feelings)
            out.append((f"{a} was {how} because they {why}. how did {a} feel?", f"{a} felt {how}."))
        elif kind == 4:
            out.append((f"{a} cooked {f} for {b}, and {c} washed the dishes. who cooked?" if r.random() < 0.5 else f"{a} cooked {f} for {b}. who was the {f} for?", None))
            out[-1] = (out[-1][0], f"{a} cooked." if out[-1][0].endswith("who cooked?") else f"The {f} {'was' if f in ('soup', 'salad', 'pie', 'curry') else 'were'} for {b}.")
        elif kind == 5:
            out.append((f"{a} has {m} {t}s and gets {k} more from {b}. how many {t}s does {a} have now?", f"{a} has {m + k} {t}s now, because {m} + {k} = {m + k}."))
        elif kind == 6:
            pet = r.choice(pets)
            out.append((f"{a}'s {pet} is called {c}. it is asleep by the {p}. what is the name of the {pet}?", f"The {pet} is called {c}."))
        elif kind == 7:
            first, last = r.choice([(p, w), (w, p)])
            ask = r.choice(["first", "last"])
            out.append((f"{a} went to the {first}, and after that to the {last}. where did {a} go {ask}?", f"{a} went to the {first if ask == 'first' else last} {ask}."))
        else:
            out.append((f"{a} gave {b} a {t}. {b} gave {c} a {u}. what did {c} get, and from whom?", f"{c} got a {u} from {b}."))
    return list(dict.fromkeys(out))


if __name__ == "__main__":
    facts = table_facts()
    for asks, key, text in facts:
        assert re.search(rf"(?<!\w)({key})(?!\w)", text.lower()), (key, text)
    assert all(a and q for q, a in stories(500))
    assert all(len(tests) >= 3 for _, _, tests, _ in code_checks())
    print(len(facts), "facts,", len(list(new_code())), "python problems,", len(stories(500)), "stories ok")
