> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Reproduce one study estimate

In a notebook of your own, draw one simulated data set for the first question with
tenthdigit_study.simulate.rates and a seed you choose, and compute the value weighted gap between the
effective and the statutory rate yourself, with numpy and without calling the estimators package.

Save the notebook as answers/study-estimate/notebook.ipynb and write
answers/study-estimate/estimate.json as `{"seed": <your seed>, "gap": <your figure>}`.

The checker draws the same data from your seed, runs the study's own estimator, and passes when your
figure matches it to six decimal places. Every number here is simulated.
