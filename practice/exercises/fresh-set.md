> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Collect a fresh set by hand

Collect forty rulings from the last sixty days, read one by one on the public rulings site in a
browser. Never scrape the site and never script a download. For each ruling write the ruling
number, its date, the product facts in your own words, and the code it gives.

Write them to answers/fresh-set/rulings.csv with the header `ruling,date,facts,code`.

- ruling: the ruling number as printed, a letter N or H and six digits.
- date: the date of the ruling, as YYYY-MM-DD.
- facts: what the product is, what it is made of and what it is for, in your own words. Leave out
  every company, brand and person name, and never copy the code into the facts.
- code: the ten digit code the ruling gives, dotted, such as 9403.60.80.81.

The checker wants forty rows with distinct ruling numbers, every date within sixty days before the
day you run it (or the day you pass with --as-of), facts that do not give away their own code, and a
code in force on the ruling date when the store is on disk.
