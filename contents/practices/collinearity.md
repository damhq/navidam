---
layout: baserefs
title: "Collinearity"
practice_status_key: "Colinear inputs"
parent: "Good practices"
nav_order: 4
author: "Luca Santini, reviewed by Joaquim Estopinan | December 16, 2017"
categories:
- practices
---

## Table of Contents
{: .no_toc .text-delta }
1. TOC
{:toc}

Collinearity arises when two or more predictor variables in a model are linearly related. This makes the parameter estimate tricky because one variable can partly explain the effect of the other. The model may therefore be unable to correctly estimate the relative contribution of collinear variables and attribute likely causes of the response changes. We can visualize the problem in a simple multiple regression exercise. A multiple regression tries to identify the multidimensional plane that best explains the relation between the predictors and the response variable. For simplicity, let's imagine a case where we have two predictors and these are highly collinear. The algorithm will try to fit a plane but the tridimensional space will have points scattered around one axis, making it hard to identify the right coefficients. This makes the fitting very sensitive to outliers, so that small differences in the dataset can have important effect on the coefficient estimates.

![Multiple regression planes illustrating collinearity between predictors]({{ site.baseurl }}/assets/images/collinearity.png){: width="100%" }

## Why is it a problem?

If the effect of the collinear variables cannot be correctly separated, then statistical inference will be imprecise. Collinearity does not only make coefficient estimates unreliable, but by increasing their variance the model may fail to reject a false null hypothesis (type II error). In other words, a coefficient is not significant while it should be significant.

If statistical inference is wrong, model extrapolations will also be wrong. The model will be incapable of predicting outside the range of observed range of the predictors. While extrapolation should always be taken with caution, collinearity increases the chance of errors. On the contrary, collinearity is not an issue per se if the goal is only to predict within the range of observed predictors, i.e. the model is capable of predicting the response variable within a given range of the predictors even though the coefficients do not reflect the real variable contributions.

For attribution, the problem is sharper. A coefficient is read as the effect of one variable while the others are held constant, but when two predictors move together the data contain few cases where one changes and the other does not. Each effect is then estimated from that small independent share of variation: its confidence interval is wide, and its value can change markedly, even in sign, from one sample or model specification to another. In an analysis of the UKIP vote across English and Welsh constituencies {% cite johnston2018confounding %}, household deprivation had a positive coefficient on its own and a negative one once educational qualifications were added, although the VIF for this pair was only 1.96. A low VIF therefore does not show that coefficients can be read safely. That judgement rests on the assumed causal structure {% cite arif2023applying %}.

## What causes collinearity?

Collinearity is a common issue in ecology, and can arise from multiple cases reflecting genuine direct or indirect ecological relationships. For example, two collinear variables can be both influenced by the same latent variable Z (they are both mediators of Z influence on the response), or one of the predictors X1 be a parent of both the other (collinear) predictor X2 and the response variable Y (X1 is a confounder for X2 —> Y, , see page [A primer on causal graphs]({% link contents/practices/graphs.md %})). Mediators, confounders and colliders can be collinear with the predictor variable of interest (exposure variable).

In other cases, collinearity may simply reflect spurious relationships among predictors, that is variables collinear by chance. This is common when sample size is small (hence not-representative) or when the model includes an excessive number of variables. When dealing with small samples, increasing the sample size can be sufficient to reduce collinearity to an acceptable level.

## How do we detect collinearity?

The two most common approaches to detect collinearity are the Pearson correlation coefficient, and the Variance Inflation Factors (VIF). Pearson correlation measures the collinearity between two variables, where values close to -1 or +1 indicate high levels of collinearity. While the Pearson correlation coefficient is a direct measure of collinearity, it doesn’t really tell us the effect collinearity is going to have on our model.

In contrast, VIF quantify how much variance of a regression coefficient is inflated due to multi-collinearity. VIF range from 1 to infinity, with higher values indicating a stronger effect of collinearity on the estimates. Contrary to the Pearson coefficient that provide a value per pair of variables, VIF return a value per variable.

In real-world data, there is always some degree of collinearity between predictor variables, so the question is to what extent is a given amount of collinearity a problem?

A classical rule of thumb is using a threshold of \|0.7\| of the Pearson correlation coefficient. This threshold has been backed up by simulation showing that values <\|0.7\| have a negligible effect on the coefficient estimates {% cite dormann2013collinearity %}. In the case of VIF there are multiple thresholds used in the literature, ranging from 10 to 2. Common ones are 10, 5, 4 and 2.

## How to deal with collinearity for prediction?

### Removal of variables

Collinearity can be dealt with in several way. The most common approach consists in the removal of variables to ensure that no pair of predictor variables exceed a determined collinearity threshold. But how shall we decide on what variable to exclude and what to retain?

The answer to this question is generally linked to the scope of the model (which among two collinear variables is of more interest for the study?) or the hypothesized causal structure.

Reducing a set of variables to the adjustment set of in a structural causal modeling framework is sometimes sufficient to avoid the problem of collinearity (e.g. {% cite arif2023applying --style _bibliography/narrative %}). For example, if collinearity exists between an exposure and a mediator variable, collinearity would be addressed by removing the mediator. However, if collinearity exists between the exposure and a confounder, we cannot remove the confounder without introducing another bias. However, assuming DAGs are correctly specified, causal models are less sensitive to collinearity than typical multiple regression approaches adhering to a causal salads model; collinearity becomes a problem only when Pearson’s r is really high. Keeping a collinear confounder therefore costs precision, not bias: effect estimates will have higher variance, so be less precise, but remain unbiased according to structural causal model theory, provided the form of the model is also right and the variables are measured with little error.

When using VIFs, the variable removal can follow the order of VIF values, from the higher to the lower until all VIF values fall below a pre-defined threshold.

### Clustering and dimensionality reduction

Another approach to determine what variables to retain is through the identification of groups of collinear variables. This can be achieved through Principal component analysis (PCA) by identifying variables with loading on the same component above a pre-defined threshold (e.g. 0.32 equating to 10% of the variance, {% cite booth1994identifying --style _bibliography/narrative %}), or through actual clustering techniques. Once clusters of collinear variables are identified, a variable per cluster can be chosen based on their centrality to the cluster, their relationship with the response variable, or by conducting a PCA on the cluster of variables and use the orthogonal axes as predictors. If you want to know more about the specific procedures, we suggest the reading of [Dormann et al. (2013)](#dormann2013collinearity).

When retaining the identity of individual variables is not relevant, a PCA can be conducted on a larger set of variables (irrespective of collinearity) and use the axes as predictors. Varimax rotation techniques can help aligning the axes with specific variables enhancing their interpretability. Typically, only axes above a pre-defined threshold of cumulative variance are chosen (e.g. >70%).

### Regularization

Regularization techniques can also help mitigating the effect of collinearity in two different ways. Regularization approaches add a penalty to coefficient estimates gradually shrinking them to zero. The right amount of shrinking is then selected based on the predictive error estimated through validation or through the application of Information Criteria. In ridge regression, coefficients get asymptotically close to zero, but never reach it. By biasing coefficients towards 0, coefficients are less free to change making them less sensitive to outliers, hence limiting the effect of multicollinearity. This stabilises the estimates from one sample to another but does not remove the correlation between predictors: ridge tends to share the effect between correlated variables, so it is suited to prediction rather than to estimating causal effects. Other regularization techniques such as the Lasso, instead, tend to shrink some coefficients to zero, therefore practically removing them from the model. In a Bayesian framework, regularization can be achieved through the use of informative priors.

## Attribution: let the research question decide

How to handle collinearity depends on what the model is for, and {% cite gregorich2021regression --style _bibliography/narrative %} argue that dropping a variable should not be the default. Diagnostics measure how strongly predictors are related, not whether each is needed to answer the question. In their climate example, calendar year and CO2 emissions are strongly correlated (r = 0.93, VIF = 7.1) and the diagnostics point to removing one, yet the aim is to separate the effect of emissions from the long-term trend, which is impossible once either is gone. The table below sums up the options by aim.

**Options for dealing with collinearity by research aim** (adapted from Table 3 of {% cite gregorich2021regression --style _bibliography/narrative %}, CC BY 4.0)

| Aim and option | What you do | What to keep in mind |
| --- | --- | --- |
| Description | | |
| Drop a variable | Remove one of the correlated predictors | Steadier estimates, but coefficients change meaning |
| Summary score | Merge the correlated predictors into one index | Most predictive value is kept; individual roles are lost |
| Prediction | | |
| Information criteria | Compare candidate models, e.g. with AIC | Selects for predictive performance, not for meaningful coefficients |
| Attribution (explanation) | | |
| Causal reasoning | Choose exposure and confounders from causal assumptions | Keep both, however correlated; accept wider intervals |

The methods described above remain useful, but for attribution they can change the question being answered. For attribution, we suggest:

- *Start from the causal structure.* State which variable is the exposure and which are confounders, mediators or colliders; no collinearity diagnostic can tell them apart. Whether a mediator stays in the model depends on whether the total or the direct effect is wanted.
- *Check which coefficients are affected.* Collinearity among adjustment variables whose coefficients are not interpreted can be ignored, as long as the exposure is not involved ({% cite allison2012when %}).
- *Show how fragile the conclusions are.* Report the correlations among predictors, refit a few defensible alternative models and compare the sign and size of the effects of interest ({% cite obrien2017dropping %}). If they change substantially, say so.

### The econometric view

Collinearity between an exposure and a confounder is not a problem of causal identification: the causal graph still tells which confounders to adjust for, and adjustment is still needed to avoid bias. It is a problem of statistical estimation: the model struggles to separate the two contributions, which inflates variances and gives unstable or imprecise estimates. {% cite goldberger1991course --style _bibliography/narrative %} likens this to having too little data. Wide standard errors then rightly reflect how little the data can say ({% cite caplan2005multicollinearity %}). It helps to separate two questions.

- *What is the relative contribution of the exposure and of the confounder?* Under strong collinearity there is no reliable answer, because the variance they explain together cannot be cleanly partitioned between them.
- *What is the causal effect of the exposure on the outcome?* This is still well defined by the causal graph, but in practice the standard error may be very large and the estimate unstable. The confounder therefore cannot be dropped without creating bias. What can be done is the following.
  - *Use another identification strategy,* such as instrumental variables or a quasi-experimental design, if the data allow it. These rely on variation in the exposure that is not tied to the confounder, which breaks the collinearity. They rest on their own assumptions and usually estimate the effect only for the subset of cases that this variation moves.
  - *Collect more informative data,* by greatly increasing the sample size or by deliberately oversampling the rare cases where exposure and confounder diverge, and accounting for this in the analysis.
  - *Report the wider uncertainty.* It reflects a real lack of information in the data.

## Concurvity

While collinearity is a common issue in most approaches, in Generalized Additive Modelling framework we should also be concerned about concurvity. Concurvity occurs when some smooth term in a model could be approximated by one or more of the other smooth terms in the model, so it is the analogue of collinearity with non-linear terms. Concurvity can be detected using the concurvity() function in mgcv package, which returns a value ranging from 0 to 1, with higher values indicating higher levels of concurvity. Here too, there is no accepted standard, authors generally use different thresholds such as 0.3, 0.5, 0.75 or 0.8.
