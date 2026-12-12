> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Classify ten products by hand

Classify the ten products below with the general rules of interpretation, by reading the schedule
yourself. Then run each one through the desk and write down where the desk and you differ, and why.

Write answers/classify-by-hand/answers.csv with the header `product,code,rule,desk_code`.

- product: the product id below.
- code: your ten digit code, dotted.
- rule: the general rule that decided it, such as 1, 3(a) or 6.
- desk_code: the code the desk proposed, dotted, or the word abstained.

Then write answers/classify-by-hand/differences.md with one section per product where your code and
the desk's differ, headed by Product and its letter, such as `## Product C`, saying which reading is right and why.

The products, written for this exercise:

| Product | Facts |
| --- | --- |
| A | A dining chair with a frame of solid oak and a seat upholstered in polyester fabric over foam. |
| B | An electric table lamp for a living room, with a glazed ceramic base and a cotton fabric shade. |
| C | A bath towel of cotton terry fabric, woven, not printed. |
| D | A dinner plate of porcelain, sold on its own, not as part of a set. |
| E | A drinking tumbler of soda lime glass, machine made, not lead crystal. |
| F | A storage box with a lid, of polypropylene, for keeping household items. |
| G | A kitchen colander of stainless steel, stamped from sheet. |
| H | A flat bed sheet, printed, woven from a blend of cotton and polyester, more cotton than polyester by weight. |
| I | A coffee mug of stoneware, glazed. |
| J | A folding chair with a steel frame and a seat and back of plain steel, not upholstered. |

The checker wants all ten products once each, codes and desk codes in the dotted form, codes in
force on the as of date when the store is on disk, a general rule by its number, and a section in
differences.md for every product where the two codes differ.
