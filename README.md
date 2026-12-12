# Critical Infrastructure Network Interdiction Lab

Interactive Streamlit application for exploring defender–attacker optimization on synthetic critical-infrastructure networks.

Problem: Imagine an electricity transmission network, telecommunications network or logistics network. An adversary can disrupt a limited number of components. Which components should be protected to minimize the impact of disruptions?

This is a fascinating bilevel optimization problem.

## Application Preview

<p align="center">
  <img src="https://github.com/JaydipSen/Critical_Infrastructure_Network_Interdiction_Lab/raw/main/images/1_network_interdiction.jpg"
       alt="Critical Infrastructure Network Interdiction Lab"
       width="900">
</p>

## Features
- Generate small-world, random connected, grid and scale-free topologies.
- Configure node count, link capacities, attack budget and protection budget.
- Visualise the network, source, sink and link capacities.
- Optimise protection using exact bilevel enumeration for tractable instances.
- Fall back to a greedy protection heuristic when enumeration is too large.
- Simulate manual link disruptions and compare before/after maximum flow.
- Rank critical links and nodes by single-component failure impact.
- Inspect protection-plan comparisons and worst-case attacker responses.

## Application Screenshots

1. Network Overview

<p align="center">   <img src="https://github.com/JaydipSen/Critical_Infrastructure_Network_Interdiction_Lab/raw/main/images/2_Network_Overview.jpg"        alt="Network Overview"        width="900"> </p>

2. Protection Optimisation

<p align="center">   <img src="https://github.com/JaydipSen/Critical_Infrastructure_Network_Interdiction_Lab/raw/main/images/3_Protection_Optimization.jpg"        alt="Protection Optimisation"        width="900"> </p>

3. Attack Simulator

<p align="center">   <img src="https://github.com/JaydipSen/Critical_Infrastructure_Network_Interdiction_Lab/raw/main/images/4_Attack_Simulator.jpg"        alt="Attack Simulator"        width="900"> </p>

4. Critical Component Analysis

<p align="center">   <img src="https://github.com/JaydipSen/Critical_Infrastructure_Network_Interdiction_Lab/raw/main/images/5_Critical_Component_Analysis.jpg"        alt="Critical Component Analysis"        width="900"> </p>

5. Algorithm Laboratory

<p align="center">   <img src="https://github.com/JaydipSen/Critical_Infrastructure_Network_Interdiction_Lab/raw/main/images/6_Algorithm_Laboratory.jpg"        alt="Algorithm Laboratory"        width="900"> </p>

## Mathematical model
Let E be the physical links, P the links protected by the defender, and A the links disrupted by the attacker.

- Defender: |P| <= B_D
- Attacker: A is a subset of E excluding P, and |A| <= B_A
- Service measure: maximum flow from source node 0 to sink node n-1 after removing A.

Objective:

`max_P min_A MaxFlow(G after removing A)`

Each physical link is represented by two directed arcs with equal capacity. Disrupting a physical link removes both directions.

## Algorithms
- **Bilevel optimisation:** defender moves first; attacker responds.
- **Exact enumeration:** evaluates all feasible protection and attack combinations when the total count is below an internal threshold. It is exact for the finite model when completed.
- **Greedy heuristic:** sequentially selects links that improve worst-case flow. Approximate; no global-optimality guarantee.
- **Network flow optimisation:** NetworkX maximum-flow computation.
- **Discrete robust optimisation:** worst-case attack within the disruption budget.

**Scope clarification:** Branch-and-bound, cutting-plane methods and a full bilevel MILP solver are not implemented as native solver algorithms in this release. They are discussed as research extensions. The exact method here is combinatorial enumeration.

## Run locally
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Suggested experiments
1. Compare topologies with identical budgets.
2. Increase attacker budget and observe worst-case flow.
3. Increase protection budget and measure marginal resilience improvement.
4. Compare high-capacity links with high-criticality links.
5. Compare single-link criticality rankings with optimised protection choices.
6. Compare exact and greedy results on small networks.

## Assumptions and limitations
- Single source and sink; one static commodity.
- Symmetric, bidirectional physical links.
- Uniform attack/protection costs; budgets count links.
- Attacked links are completely disabled; protected links cannot be attacked.
- Deterministic capacities; no repair, cascading failure, uncertain demand or multi-commodity flow.
- Exact enumeration grows combinatorially; larger cases use the heuristic.
- Synthetic data only. Do not use outputs as operational infrastructure-security advice without domain validation.

## Future extensions
MILP reformulation using max-flow/min-cut duality; branch-and-bound and cutting planes; heterogeneous hardening costs; multiple commodities; uncertain capacities; distributionally robust optimisation; cascading failures and restoration scheduling.
