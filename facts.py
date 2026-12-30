"""Everyday facts for Moth's lessons, each with its answer. None of them are about anything the tests ask."""

CAPITALS = """Peru Lima|Norway Oslo|Sweden Stockholm|Finland Helsinki|Denmark Copenhagen|Poland Warsaw|Portugal Lisbon|Ireland Dublin|Austria Vienna|Hungary Budapest|Turkey Ankara|Kenya Nairobi|Cuba Havana|Chile Santiago|Argentina Buenos Aires|Colombia Bogotá|Thailand Bangkok|Vietnam Hanoi|Indonesia Jakarta|India New Delhi|South Korea Seoul|Australia Canberra|Russia Moscow|Ukraine Kyiv|Belgium Brussels|the Netherlands Amsterdam|Switzerland Bern|Iran Tehran|Iraq Baghdad|Morocco Rabat|Ethiopia Addis Ababa|Philippines Manila|Brazil Brasília|Mexico Mexico City|the United Kingdom London|the United States Washington"""
SPLIT = {"South Korea": 2, "the Netherlands": 2, "the United Kingdom": 3, "the United States": 3}

# (question, the word the answer must have, a full right answer)
OTHERS = [
    ("which planet do we live on?", "earth", "We live on Earth."), ("which planet is the hottest?", "venus", "Venus is the hottest planet in our solar system."),
    ("which planet is the smallest?", "mercury", "Mercury is the smallest planet in our solar system."), ("which planet is farthest from the sun?", "neptune", "Neptune is the planet farthest from the Sun."),
    ("what is the star at the center of our solar system?", "sun", "The Sun is the star at the center of our solar system."), ("what goes around the earth and lights up the night?", "moon", "The Moon goes around the Earth."),
    ("what galaxy do we live in?", "milky way", "We live in the Milky Way galaxy."), ("who was the first president of the united states?", "washington", "George Washington was the first president of the United States."),
    ("who discovered gravity after watching an apple fall?", "newton", "Isaac Newton is known for describing gravity, and the story says a falling apple inspired him."),
    ("who came up with the theory of relativity?", "einstein", "Albert Einstein came up with the theory of relativity."), ("who invented the light bulb that people could buy for their homes?", "edison", "Thomas Edison developed the first practical light bulb sold for homes."),
    ("which scientist discovered radium?", "curie", "Marie Curie discovered radium, together with Pierre Curie."), ("who described evolution by natural selection?", "darwin", "Charles Darwin described evolution by natural selection."),
    ("who wrote the harry potter books?", "rowling", "J.K. Rowling wrote the Harry Potter books."), ("who wrote charlie and the chocolate factory?", "dahl", "Roald Dahl wrote Charlie and the Chocolate Factory."),
    ("which author created sherlock holmes?", "doyle", "Arthur Conan Doyle created Sherlock Holmes."), ("who wrote the novel 1984?", "orwell", "George Orwell wrote 1984."),
    ("who wrote the adventures of tom sawyer?", "twain", "Mark Twain wrote The Adventures of Tom Sawyer."), ("which artist painted sunflowers and cut off part of his ear?", "gogh", "Vincent van Gogh painted Sunflowers and cut off part of his ear."),
    ("who painted the ceiling of the sistine chapel?", "michelangelo", "Michelangelo painted the ceiling of the Sistine Chapel."), ("which artist is famous for guernica?", "picasso", "Pablo Picasso painted Guernica."),
    ("which composer wrote the moonlight sonata?", "beethoven", "Ludwig van Beethoven wrote the Moonlight Sonata."), ("what metal is liquid at room temperature?", "mercury", "Mercury is a metal that is liquid at room temperature."),
    ("what is the chemical symbol of iron?", "fe", "The chemical symbol for iron is Fe."), ("which element has the symbol na?", "sodium", "Na is the symbol for sodium."), ("which gas makes up most of the air?", "nitrogen", "Nitrogen makes up about 78% of the air."),
    ("which gas makes balloons float?", "helium", "Helium makes balloons float because it is lighter than air."), ("what is table salt made of?", "sodium", "Table salt is sodium chloride."), ("what force pulls things toward the ground?", "gravity", "Gravity pulls things toward the ground."),
    ("what do you call water when it turns into a gas?", "vapor", "Water that turns into a gas is called water vapor."), ("at what temperature in celsius does water boil?", "100", "Water boils at 100 degrees Celsius at sea level."),
    ("which organ pumps blood around the body?", "heart", "The heart pumps blood around the body."), ("which organ do we think with?", "brain", "We think with our brain."), ("which organs do we breathe with?", "lungs", "We breathe with our lungs."),
    ("what is the biggest organ of the human body?", "skin", "The skin is the biggest organ of the human body."), ("how many bones does an adult have?", "206", "An adult has 206 bones."), ("how many teeth does an adult usually have?", "32", "An adult usually has 32 teeth, counting wisdom teeth."),
    ("what is the longest bone in the body?", "femur", "The femur, or thigh bone, is the longest bone in the body."), ("which part of the eye gives it its color?", "iris", "The iris gives the eye its color."),
    ("which bird is the biggest?", "ostrich", "The ostrich is the biggest bird."), ("which bird can fly backwards?", "hummingbird", "The hummingbird can fly backwards."), ("which animal has a trunk?", "elephant", "An elephant has a trunk."),
    ("which animal has black and white stripes?", "zebra", "A zebra has black and white stripes."), ("which animal carries its baby in a pouch?", "kangaroo", "A kangaroo carries its baby in a pouch."), ("what does a caterpillar turn into?", "butterfly", "A caterpillar turns into a butterfly or a moth."),
    ("what does a tadpole grow into?", "frog", "A tadpole grows into a frog."), ("what do you call a baby cat?", "kitten", "A baby cat is called a kitten."), ("what do you call a baby cow?", "calf", "A baby cow is called a calf."), ("what do you call a baby sheep?", "lamb", "A baby sheep is called a lamb."),
    ("what do pandas mostly eat?", "bamboo", "Pandas mostly eat bamboo."), ("how many arms does an octopus have?", "eight|8", "An octopus has eight arms."), ("how many legs does an insect have?", "six|6", "An insect has six legs."), ("how many wings does a butterfly have?", "four|4", "A butterfly has four wings."),
    ("what is the longest river in south america?", "amazon", "The Amazon is the longest river in South America."), ("which river flows through egypt?", "nile", "The Nile flows through Egypt."), ("which river runs through london?", "thames", "The Thames runs through London."),
    ("what is the highest mountain in the world?", "everest", "Mount Everest is the highest mountain in the world."), ("what is the biggest hot desert?", "sahara", "The Sahara is the biggest hot desert in the world."), ("which continent is egypt in?", "africa", "Egypt is in Africa."),
    ("which continent is the coldest?", "antarctica", "Antarctica is the coldest continent."), ("which continent is brazil in?", "south america", "Brazil is in South America."), ("which country is shaped like a boot?", "italy", "Italy is shaped like a boot."),
    ("which country are the pyramids of giza in?", "egypt", "The pyramids of Giza are in Egypt."), ("which country is the taj mahal in?", "india", "The Taj Mahal is in India."), ("which country is machu picchu in?", "peru", "Machu Picchu is in Peru."), ("which city has the statue of liberty?", "new york", "The Statue of Liberty is in New York City."),
    ("which country is home to kangaroos and koalas?", "australia", "Kangaroos and koalas live in Australia."), ("which is the biggest country by area?", "russia", "Russia is the biggest country by area."), ("what language do people speak in mexico?", "spanish", "People in Mexico mostly speak Spanish."),
    ("what language do people speak in austria?", "german", "People in Austria speak German."), ("what money do people use in japan?", "yen", "People in Japan use the yen."), ("what money do people use in the uk?", "pound", "People in the UK use the pound."), ("what money do people use in germany?", "euro", "People in Germany use the euro."),
    ("how many minutes are in an hour?", "60|sixty", "There are 60 minutes in an hour."), ("how many seconds are in a minute?", "60|sixty", "There are 60 seconds in a minute."), ("how many weeks are in a year?", "52", "There are 52 weeks in a year."), ("how many days does february have in a leap year?", "29", "February has 29 days in a leap year."),
    ("how many years are in a century?", "100|hundred", "There are 100 years in a century."), ("how many years are in a decade?", "10|ten", "There are 10 years in a decade."), ("how many centimeters are in a meter?", "100|hundred", "There are 100 centimeters in a meter."), ("how many grams are in a kilogram?", "1000|1,000|thousand", "There are 1,000 grams in a kilogram."),
    ("how many sides does a pentagon have?", "five|5", "A pentagon has five sides."), ("how many sides does an octagon have?", "eight|8", "An octagon has eight sides."), ("how many corners does a square have?", "four|4", "A square has four corners."), ("how many letters are in the english alphabet?", "26", "There are 26 letters in the English alphabet."),
    ("how many players does a soccer team have on the field?", "eleven|11", "A soccer team has eleven players on the field."), ("how many strings does a normal guitar have?", "six|6", "A normal guitar has six strings."), ("how many keys does a full piano have?", "88", "A full piano has 88 keys."), ("which sport is played at wimbledon?", "tennis", "Tennis is played at Wimbledon."),
    ("what do you get when you mix blue and yellow paint?", "green", "Mixing blue and yellow paint makes green."), ("what do you get when you mix red and white paint?", "pink", "Mixing red and white paint makes pink."), ("what color is a ripe strawberry?", "red", "A ripe strawberry is red."), ("what color is a ripe lemon?", "yellow", "A ripe lemon is yellow."), ("what color are most leaves in summer?", "green", "Most leaves are green in summer."),
    ("what is bread mainly made from?", "flour|wheat", "Bread is mainly made from flour."), ("what fruit is wine made from?", "grape|grapes", "Wine is made from grapes."), ("what is chocolate made from?", "cocoa|cacao", "Chocolate is made from cocoa beans."), ("what is cheese made from?", "milk", "Cheese is made from milk."), ("what vitamin do we get from sunlight?", "d", "Sunlight helps our bodies make vitamin D."),
    ("what is a baby frog called?", "tadpole", "A baby frog is called a tadpole."), ("which month comes after june?", "july", "July comes after June."), ("which month is the shortest?", "february", "February is the shortest month."), ("which season comes after winter?", "spring", "Spring comes after winter."), ("in which direction does the sun rise?", "east", "The Sun rises in the east."),
    ("which ship sank in 1912 after hitting an iceberg?", "titanic", "The Titanic sank in 1912 after hitting an iceberg."), ("in which year did world war two end?", "1945", "World War Two ended in 1945."), ("who was the first person to walk on the moon?", "armstrong", "Neil Armstrong was the first person to walk on the Moon."),
    ("which ancient people built the colosseum?", "roman|romans", "The ancient Romans built the Colosseum."), ("what does www stand for?", "world wide web", "WWW stands for World Wide Web."), ("what does cpu stand for?", "central processing unit", "CPU stands for central processing unit."), ("which company makes the iphone?", "apple", "Apple makes the iPhone."), ("what do you use to measure temperature?", "thermometer", "You use a thermometer to measure temperature."),
    ("which instrument tells you which way is north?", "compass", "A compass tells you which way is north."), ("what do you call a doctor for teeth?", "dentist", "A doctor for teeth is called a dentist."), ("what do you call a scientist who studies stars?", "astronomer", "A scientist who studies stars is called an astronomer."), ("what is the opposite of ancient?", "modern", "The opposite of ancient is modern."),
]


def all_facts():
    out = []
    for i, pair in enumerate(CAPITALS.split("|")):
        w = pair.split()
        n = next((k for name, k in SPLIT.items() if pair.startswith(name)), 1)
        country, city = " ".join(w[:n]), " ".join(w[n:])
        key = city.lower() + {"Bogotá": "|bogota", "Brasília": "|brasilia", "Kyiv": "|kiev"}.get(city, "")
        out.append(([f"which city is the capital of {country.lower()}?", f"do you know {country.lower()}'s capital city?"][i % 2], key, f"{city} is the capital of {country[0].upper() + country[1:]}."))
    return out + OTHERS


if __name__ == "__main__":   # self-check
    import re
    for q, key, a in all_facts():
        assert re.search(rf"\b({key})\b", a.lower()), (q, key, a)
    print(len(all_facts()), "facts ok")
