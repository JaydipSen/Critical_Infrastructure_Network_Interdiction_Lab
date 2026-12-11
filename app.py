import streamlit as st
import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from itertools import combinations
from math import comb
import time

st.set_page_config(page_title="Critical Infrastructure Interdiction Lab",page_icon="🛡️",layout="wide")
st.title("🛡️ Critical Infrastructure Network Interdiction Lab")
st.markdown("**Research question:** How should limited protection resources be allocated to maximise infrastructure resilience when an adversary can disrupt a limited number of network links?")
st.write("Explore a defender–attacker game on synthetic electricity, telecommunications, transport or logistics-style networks.")

with st.sidebar:
    st.header("Network configuration")
    topology=st.selectbox("Topology",["Small-world","Random connected","Grid","Scale-free"])
    n=st.slider("Number of nodes",6,30,12)
    density=st.slider("Random connection probability",0.10,0.65,0.25,0.05)
    seed=st.number_input("Random seed",0,99999,17)
    cmin,cmax=st.slider("Link capacity range",1,30,(5,20))
    st.header("Adversarial budgets")
    attack_budget=st.slider("Attacker budget (links)",0,6,2)
    protect_budget=st.slider("Defender budget (links)",0,6,2)
    mode=st.radio("Optimisation method",["Automatic (exact when tractable)","Greedy heuristic"])

def make_network(kind,n,p,seed,cmin,cmax):
    rng=np.random.default_rng(int(seed))
    if kind=="Grid":
        r=max(2,int(np.floor(np.sqrt(n)))); c=int(np.ceil(n/r))
        raw=nx.grid_2d_graph(r,c)
        raw=raw.subgraph(list(raw.nodes())[:n]).copy()
        G=nx.convert_node_labels_to_integers(raw)
    elif kind=="Small-world":
        k=min(4,n-1); k=k if k%2==0 else k-1
        G=nx.watts_strogatz_graph(n,max(2,k),0.25,seed=int(seed))
    elif kind=="Scale-free":
        G=nx.barabasi_albert_graph(n,min(2,n-1),seed=int(seed))
    else:
        G=nx.erdos_renyi_graph(n,p,seed=int(seed))
    if not nx.is_connected(G):
        comps=sorted(nx.connected_components(G),key=len,reverse=True)
        for a,b in zip(comps[:-1],comps[1:]):
            G.add_edge(next(iter(a)),next(iter(b)))
    D=nx.DiGraph(); D.add_nodes_from(G.nodes())
    edges=sorted(tuple(sorted(e)) for e in G.edges())
    caps={}
    for u,v in edges:
        cap=int(rng.integers(cmin,cmax+1)); caps[(u,v)]=cap
        D.add_edge(u,v,capacity=cap); D.add_edge(v,u,capacity=cap)
    pos=nx.spring_layout(G,seed=int(seed))
    return G,D,edges,caps,pos

G,D,edges,caps,pos=make_network(topology,n,density,seed,cmin,cmax)
source,sink=0,n-1
def maxflow(attacks=()):
    H=D.copy()
    for u,v in attacks:
        H.remove_edges_from([(u,v),(v,u)])
    try:
        if not nx.has_path(H,source,sink): return 0.0
        return float(nx.maximum_flow_value(H,source,sink,capacity="capacity"))
    except: return 0.0

baseline=maxflow()
m=len(edges)
def exact_opt():
    p=min(protect_budget,m); a=min(attack_budget,m-p)
    nd=comb(m,p); na=comb(m-p,a)
    if nd*na>150000: return None
    best=-1; bestP=(); bestA=(); rows=[]
    for P in combinations(edges,p):
        remaining=[e for e in edges if e not in P]
        worst=float("inf"); worstA=()
        for A in combinations(remaining,a):
            f=maxflow(A)
            if f<worst: worst,worstA=f,A
        rows.append((P,worst,worstA))
        if worst>best: best,bestP,bestA=worst,P,worstA
    return best,bestP,bestA,rows,nd*na

def greedy_worst_case(available, k):
    # Fast sequential attack construction; avoids enumerating all attack combinations.
    attacked=[]
    remaining=list(available)
    for _ in range(min(k,len(remaining))):
        if not remaining: break
        candidate=min(remaining,key=lambda e:maxflow(tuple(attacked+[e])))
        attacked.append(candidate)
        remaining.remove(candidate)
    return maxflow(tuple(attacked)),tuple(attacked)

def greedy_opt():
    P=[]
    for _ in range(min(protect_budget,m)):
        chosen=None; score=-1
        for e in edges:
            if e in P: continue
            rem=[x for x in edges if x not in P+[e]]
            worst,_=greedy_worst_case(rem,attack_budget)
            if worst>score: score,chosen=worst,e
        if chosen is not None: P.append(chosen)
    rem=[e for e in edges if e not in P]
    value,A=greedy_worst_case(rem,attack_budget)
    return value,tuple(P),tuple(A),[(tuple(P),value,tuple(A))],None

tabs=st.tabs(["Network overview","Protection optimisation","Attack simulator","Critical components","Algorithm laboratory"])
with tabs[0]:
    st.subheader("Generated infrastructure network")
    a,b,c,d=st.columns(4)
    a.metric("Nodes",len(G)); b.metric("Physical links",m); c.metric("Baseline max flow",f"{baseline:.1f}"); d.metric("Attacker / defender budget",f"{attack_budget} / {protect_budget}")
    ex=[]; ey=[]
    for u,v in edges:
        ex += [pos[u][0],pos[v][0],None]; ey += [pos[u][1],pos[v][1],None]
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=ex,y=ey,mode="lines",line=dict(color="#9aa0a6",width=1.5),hoverinfo="none",name="Physical links"))
    fig.add_trace(go.Scatter(x=[pos[i][0] for i in G],y=[pos[i][1] for i in G],mode="markers+text",text=[str(i) for i in G],textposition="top center",marker=dict(size=18,color=["#d62728" if i==source else "#2ca02c" if i==sink else "#4c78a8" for i in G]),name="Nodes"))
    fig.update_layout(height=520,showlegend=True,margin=dict(l=5,r=5,t=15,b=5),xaxis_visible=False,yaxis_visible=False)
    st.plotly_chart(fig,use_container_width=True)
    st.caption("Red = source; green = sink; blue = intermediate node. Physical links are represented by equal-capacity arcs in both directions.")
    st.dataframe(pd.DataFrame([{"Link":f"{u}–{v}","Capacity":caps[(u,v)]} for u,v in edges]),use_container_width=True)

with tabs[1]:
    st.subheader("Bilevel defender–attacker model")
    st.latex(r"\\max_{P:|P|\\leq B_D}\\;\\min_{A\\subseteq E\\setminus P,\\ |A|\\leq B_A}\\;\\mathrm{MaxFlow}(G\\setminus A)")
    st.markdown("The defender commits to protected links first. The attacker then chooses disruptions from the remaining links. The objective is to maximise the worst-case surviving source-to-sink throughput.")
    if st.button("Optimise protection plan",type="primary"):
        t0=time.perf_counter()
        res=exact_opt() if mode.startswith("Automatic") else None
        method="Exact bilevel enumeration"
        if res is None:
            res=greedy_opt(); method="Greedy heuristic (approximate)"
        elapsed=time.perf_counter()-t0
        val,P,A,rows,count=res
        st.session_state["solution"]={"value":val,"P":P,"A":A,"rows":rows,"method":method,"elapsed":elapsed}
    if "solution" in st.session_state:
        s=st.session_state["solution"]
        st.success(f"{s['method']} · {s['elapsed']:.3f} seconds")
        a,b,c=st.columns(3)
        a.metric("Worst-case surviving flow",f"{s['value']:.1f}",delta=f"{s['value']-baseline:.1f} vs intact")
        b.metric("Protected links",len(s["P"]))
        c.metric("Links disrupted",len(s["A"]))
        st.write("**Defender protects:**",", ".join(f"{u}–{v}" for u,v in s["P"]) or "None")
        st.write("**Worst-case attacker response:**",", ".join(f"{u}–{v}" for u,v in s["A"]) or "None")
        st.metric("Resilience ratio",f"{100*s['value']/baseline:.1f}%" if baseline else "0%")
        df=pd.DataFrame([{"Protected links":", ".join(f"{u}-{v}" for u,v in P),"Worst-case flow":v,"Attacker response":", ".join(f"{u}-{v}" for u,v in A)} for P,v,A in s["rows"]])
        st.subheader("Protection plan comparison")
        st.dataframe(df.sort_values("Worst-case flow",ascending=False).head(40),use_container_width=True)
        if len(df)>1:
            st.plotly_chart(px.histogram(df,x="Worst-case flow",nbins=20,title="Distribution of worst-case flow across protection plans"),use_container_width=True)
    else: st.info("Run the optimisation to obtain a protection plan.")

with tabs[2]:
    st.subheader("Manual disruption scenario")
    labels=[f"{u}–{v}" for u,v in edges]
    chosen=st.multiselect("Select links to disrupt",labels)
    A=tuple(edges[labels.index(x)] for x in chosen)
    f=maxflow(A)
    x,y,z=st.columns(3)
    x.metric("Intact throughput",f"{baseline:.1f}"); y.metric("After disruption",f"{f:.1f}",delta=f"{f-baseline:.1f}"); z.metric("Capacity lost",f"{baseline-f:.1f}")
    st.plotly_chart(px.bar(pd.DataFrame({"Scenario":["Intact","Disrupted"],"Max flow":[baseline,f]}),x="Scenario",y="Max flow",color="Scenario",text_auto=True,title="Network performance before and after disruption"),use_container_width=True)
    if "solution" in st.session_state:
        s=st.session_state["solution"]
        st.write("Optimised worst-case attack:",", ".join(f"{u}–{v}" for u,v in s["A"]) or "None")

with tabs[3]:
    st.subheader("Critical link and node analysis")
    rows=[]
    for e in edges:
        f=maxflow((e,))
        rows.append({"Link":f"{e[0]}–{e[1]}","Capacity":caps[e],"Flow after failure":f,"Flow loss":baseline-f,"Impact (%)":100*(baseline-f)/baseline if baseline else 0})
    edf=pd.DataFrame(rows).sort_values("Flow loss",ascending=False)
    st.plotly_chart(px.bar(edf.head(15),x="Link",y="Flow loss",color="Impact (%)",title="Critical links: impact of single-link failure"),use_container_width=True)
    st.dataframe(edf,use_container_width=True)
    nrows=[]
    for node in G:
        H=D.copy(); H.remove_node(node)
        try: f=nx.maximum_flow_value(H,source,sink,capacity="capacity") if source in H and sink in H and nx.has_path(H,source,sink) else 0
        except: f=0
        nrows.append({"Node":node,"Flow after node failure":f,"Flow loss":baseline-f})
    ndf=pd.DataFrame(nrows).sort_values("Flow loss",ascending=False)
    st.plotly_chart(px.bar(ndf,x="Node",y="Flow loss",title="Critical nodes: impact of single-node failure"),use_container_width=True)
    st.dataframe(ndf,use_container_width=True)
    st.markdown("These are single-component sensitivity measures. They do not capture all correlated failures or cascading effects.")

with tabs[4]:
    st.subheader("Algorithms and interpretation")
    st.markdown("""
**Network flow optimisation:** NetworkX maximum-flow calculations measure surviving source-to-sink service capacity.

**Bilevel optimisation:** The defender is the leader and the attacker is the follower. Exact mode enumerates feasible protection sets and evaluates each against all feasible attacks. When it completes, it solves the finite game exactly.

**Greedy heuristic:** When exact enumeration is too large, the app adds protections sequentially based on their effect on worst-case flow. This is approximate and has no global-optimality guarantee.

**Robust optimisation:** The inner minimisation evaluates the worst feasible disruption within the attack budget.

**Important scope note:** Branch-and-bound, cutting-plane algorithms and a general-purpose bilevel MILP solver are discussed as advanced methods but are not implemented as native solver routines in this release. Exact mode uses enumeration.

**Assumptions:** one source/sink; static single-commodity flow; symmetric physical links; uniform protection and attack costs; attacked links are fully disabled; protected links are immune; deterministic capacities.
""")
    st.info("Research extensions: max-flow/min-cut MILP reformulation, explicit branch-and-bound, cutting-plane/decomposition, heterogeneous hardening costs, multiple commodities, cascading failures and uncertain capacities.")

st.divider()
st.caption("Educational research prototype · Synthetic networks · Streamlit + NetworkX + Plotly")
