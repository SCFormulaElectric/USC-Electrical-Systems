// Grid detail router. Reads the component IDs from KiCad connectivity, never assigns nets.
#include <algorithm>
#include <cmath>
#include <string>
#include <map>
#include <set>
#include <sstream>
#include <deque>
#include <iostream>
#include <vector>
#include <queue>
#include <fstream>
#include <cstdlib>
using namespace std;
const int NK=5, INF=1000000000;
double widths[]={.2,.35,.60,1.,1.6};
int X,Y,A; int dx[8]={1,1,0,-1,-1,-1,0,1},dy[8]={0,1,1,1,0,-1,-1,-1},delta[8];
struct Cell{short occ[3][NK],via;};
vector<Cell> grid;
struct State{int f,g,src,prev;bool operator<(const State&o)const{return f==o.f?g<o.g:f>o.f;}};
struct Node{int cost,prev,mark;};
vector<Node> distmap;
struct Part{vector<int> pts;string refs;bool plane=false;bool pad=false;};
struct Net{int n,pri,wide,pl; string name;map<int,Part> groups;};
map<int,Net> nets;
int ix(int i){return (i%A)%X;}int iy(int i){return (i%A)/X;}
int idx(int x,int y,int l){return x+X*y+l*A;}
int len(int x,int y){x=abs(x);y=abs(y);return 10*max(x,y)+4*min(x,y);}
int len(int i,int j,int){return len(ix(i)-ix(j),iy(i)-iy(j));}
void mark(short &b,int n){if(!b)b=n;else if(b!=n)b=-1;}
bool freeFor(short b,int n){return !b||b==n;}
// Reversible copper stamps. Signal trees are rerouted as units, power drops per cluster.
struct Stamp{int next; short owner,ver;char layers,threshold,via;};
struct Work{int net,group,ver=1;string path;};
vector<Work> works{{}};
vector<Stamp> stamps{{}};
vector<int> heads;
vector<short> history;
deque<int> queuework;
int owner,roundno=0;
bool soft=false;
set<int> rip;
inline int occupied(int id,int layer,int w,int n,bool hit=false){
 int price=0;
 for(int a=heads[id];a;a=stamps[a].next){
  const auto &t=stamps[a];
  if(t.ver!=works[t.owner].ver)continue;
  bool same=works[t.owner].net==n;
  if(layer==3?(same?t.via==2:t.via>0):(!same&&(t.layers&(1<<layer))&&w>=t.threshold)){
   if(!soft||t.owner==owner)return INF;
   if(hit)rip.insert(t.owner);
   price=65+roundno*10;
  }
 }
 return price;
}
void obstacle(int k,int n,int g,int l,double x,double y,double a,double d,double r,string ref,double drill,bool fixed=true){
 double x0=x,x1=a,y0=y,y1=d;
 if(k==1){x0=x-a/2+r;x1=x+a/2-r;y0=y-d/2+r;y1=y+d/2-r;}
 else if(k==2)x1=x,y1=y;
 double ex=x1-x0,ey=y1-y0,den=max(1.e-16,ex*ex+ey*ey),m=r+1.06;
 Part *p=nullptr;
 if(n>0&&fixed){p=&nets[n].groups[g];if(k==1)p->refs+=ref+",";p->plane|=(l==3||k==2);p->pad|=(k==1);}
 if(l==3)l=7;
 bool square=k==1;
 int xmin=max(0,int((min(x0,x1)-m)*10)),xmax=min(X-1,int((max(x0,x1)+m)*10+1));
 int ymin=max(0,int((min(y0,y1)-m)*10)),ymax=min(Y-1,int((max(y0,y1)+m)*10+1));
 for(int j=ymin;j<=ymax;j++)for(int i=xmin;i<=xmax;i++){
  double u=i*.1,v=j*.1;
  double t=clamp(((u-x0)*ex+(v-y0)*ey)/den,0.,1.);
  double ax=square?max({x0-u,0.,u-x1}):u-x0-t*ex,ay=square?max({y0-v,0.,v-y1}):v-y0-t*ey;
  double z=sqrt(ax*ax+ay*ay)-r;
  if(z>1.05)continue;
  int id=i+j*X;
  auto&b=grid[id];
  if(!fixed){
   int w=0;while(w<NK&&z>=.20495+widths[w]/2)w++;
   if(w<NK){
    stamps.push_back({heads[id],short(owner),short(works[owner].ver),char(l),char(w),char(k==2&&z<.37?2:z<.5049)});
    heads[id]=int(stamps.size())-1;
   }
   continue;
  }
  if(z<.5049)mark(b.via,n);
  if((k==1&&z<.35999)||(k==2&&z<.37))b.via=-1;
  // Preserve the actual face of a PTH, its land and the clearance to the barrel.
  double gap=(k==1&&n<0)?.31:.20495;
  for(int layer=0;layer<3;layer++)if(l&(1<<layer)){
   for(int w=0;w<NK;w++)if(z<gap+widths[w]/2)mark(b.occ[layer][w],n);
   if(p&&layer<2){
    bool tap=k==1?abs(u-x)<max(.0501,a/2-.10)&&abs(v-y)<max(.0501,d/2-.10)&&(abs(u-x)<.051||abs(v-y)<.051):
      k==2?abs(u-x)<.0501&&abs(v-y)<.0501:(z+r<=.055&&max(abs(i),abs(j))>0);
    if(tap)p->pts.push_back(id+layer*A);
   }
  }
 }
}
int job=0,done=0,fail=0;
ostringstream of;
void output(int n,int l,int i,int j,double w){
 double x=ix(i)*.1,y=iy(i)*.1,u=ix(j)*.1,v=iy(j)*.1;
 of<<n<<" "<<(l<0?"via":l==0?"F.Cu":l==1?"B.Cu":"In2.Cu")<<" "<<x<<" "<<y<<" "<<u<<" "<<v<<" "<<w<<"\n";
 if(l<0)obstacle(2,n,0,7,x,y,0,0,w/2,"",.3,false);
 else obstacle(3,n,0,1<<l,x,y,u,v,w/2,"",0,false);
}
struct Join{int a,b,d;};
vector<int> searchpath(Net& net,Part& start, Part& end,int w,int maxlayer,int budget,bool plane,int viaweight){
 int n=net.n; ++job;
 priority_queue<State> pq;
 int xl=X,xh=0,yl=Y,yh=0;
 auto avail=[&](int k){
  return freeFor(grid[k%A].occ[k/A][w],n)&&occupied(k%A,k/A,w,n)<INF;
 };
 bool validEnd=false;
 if(!plane)for(int k:end.pts)if(avail(k)){
  distmap[k].mark=-job;distmap[k].cost=INF;
  validEnd=true;int x=ix(k),y=iy(k);xl=min(xl,x);xh=max(xh,x);yl=min(yl,y);yh=max(yh,y);
 }
 if(!plane&&!validEnd)return {};
 int best=INF,aim=-1;
 if(!plane)for(int u:start.pts)if(avail(u))for(int v:end.pts)if(avail(v)){
   int c=len(u,v,0)+(u/A!=v/A?300:0);if(c<best)best=c,aim=v;
 }
 if(!plane&&aim==-1)return {};
 auto heuristic=[&](int i){
  if(plane)return 0;
  return len(i,aim,0)*25/10;
 };
 for(int i:start.pts)if(avail(i)){
  auto &d=distmap[i];if(d.mark==-job)return {i};
  d={0,-1,job};pq.push({heuristic(i),0,i,-1});
 }
 while(!pq.empty()&&--budget>0){
  State s=pq.top();pq.pop();int i=s.src,h=i%A,layer=i/A;
  if(s.g!=distmap[i].cost)continue;
  if(plane?(freeFor(grid[h].via,n)&&occupied(h,3,0,n)<INF):distmap[i].mark==-job){
   vector<int> path;
   for(int z=i;z>=0;z=distmap[z].prev)path.push_back(z);
   return path;
  }
  for(int dir=0;dir<8;dir++){
   int j=i+delta[dir];auto&d=distmap[j];int move=(dir&1)?14:10;
   int ng=s.g+move+(layer==2?21:0)+(layer==1?1:0);
   if(s.prev>=0&&s.prev!=dir){int bend=abs(s.prev-dir);bend=min(bend,8-bend);ng+=bend==1?33:90;}
   if(abs(d.mark)==job&&d.cost<=ng)continue;
   if(!freeFor(grid[j%A].occ[layer][w],n))continue;
   int add=occupied(j%A,layer,w,n);if(add==INF)continue;ng+=add+history[j];
   if(w<net.wide&&!freeFor(grid[j%A].occ[layer][net.wide],n))ng+=net.wide>=3?4:1;
   if(abs(d.mark)==job&&d.cost<=ng)continue;
   d={ng,i,d.mark==-job?-job:job};
   pq.push({ng+heuristic(j),ng,j,dir});
  }
  if(!plane&&freeFor(grid[h].via,n)&&s.prev!=-2){
   int add=occupied(h,3,0,n);if(add==INF)continue;
   for(int z=0;z<=maxlayer;z++)if(z!=layer){
    int j=h+z*A,ng=s.g+viaweight+(z==2?450:0)+add*12+history[h+3*A];
    auto& d=distmap[j];
    if(!avail(j)||(abs(d.mark)==job&&d.cost<=ng))continue;
    d={ng,i,d.mark==-job?-job:job};
    pq.push({ng+heuristic(j),ng,j,-2});
   }
  }
 }
 return {};
}
void connect(Net&net, Part&st,Part&en,bool plane){
 int n=net.n,w;vector<int> path;
 bool reverse=false;
 if(!plane&&st.pts.size()>en.pts.size())reverse=true;
 Part& a=reverse?en:st;Part& b=reverse?st:en;
 soft=false;for(w=net.wide;w>=0;w--){
  path=searchpath(net,a,b,w,1,plane?12000:w?70000:350000,plane,net.pri<7?1050:540);
  if(path.empty()&&!plane&&w==0)path=searchpath(net,b,a,w,1,900000,false,445);
  if(path.empty()&&!plane&&w==0)path=searchpath(net,a,b,w,2,2200000,false,425);
  if(path.empty()&&!plane&&w==0)path=searchpath(net,b,a,w,2,2600000,false,430);
  if(!path.empty())break;
 }
 if(path.empty()&&roundno>0){
  soft=true;w=0;
  path=searchpath(net,a,b,w,2,820000,plane,490);
  if(path.empty()&&!plane)path=searchpath(net,b,a,w,2,950000,false,440);
  if(!path.empty()){
   auto check=[&](int id,int l){
    if(occupied(id,l,0,n,true)){
      auto &h=history[id+l*A];h=min(2000,int(h)+(l==3?450:50));
    }
   };
   if(plane)check(path[0]%A,3);
   for(int i=0;i<int(path.size());i++){
    check(path[i]%A,path[i]/A);
    if(i>0&&path[i]/A!=path[i-1]/A)check(path[i]%A,3);
   }
  }
  soft=false;
 }
 if(path.empty()){fail++;cerr<<"OPEN "<<net.name<<" "<<st.refs.substr(0,65)<<" -> "<<en.refs.substr(0,65)<<"\n";return;}
 done++;
 if(plane)output(n,-1,path[0],path[0],.6);
 int last=0;
 // Where package exits limit the width, broaden the trunk after the escape.
 vector<int> section;
 for(int i=0;i+1<int(path.size());i++){
  int x=path[i],y=path[i+1];int width=w;
  if(net.wide>w&&net.wide>=2){
   for(int m=net.wide;m>w;m--)if(freeFor(grid[x%A].occ[x/A][m],n)&&freeFor(grid[y%A].occ[y/A][m],n)&&!occupied(x%A,x/A,m,n)&&!occupied(y%A,y/A,m,n)){width=m;break;}
  }
  section.push_back(width);
 }
 for(int i=1;i<int(path.size());i++){
  int x=path[i-1],y=path[i];
  if(x/A!=y/A){output(n,-1,x,x,.6);last=i;continue;}
  if(i+1==int(path.size())||path[i+1]-y!=y-x||section[i]!=section[i-1]){
   output(n,y/A,path[last],y,widths[section[i-1]]);last=i;
  }
 }
 en.pts.insert(en.pts.end(),path.begin(),path.end());
}
int main(){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 cin>>X>>Y;X=X*10+1;Y=Y*10+1;A=X*Y;
 heads.resize(A);history.resize(4*A);grid.resize(A);distmap.resize(3*A);
 for(int i=0;i<8;i++)delta[i]=dx[i]+X*dy[i];
 for(int i=0;i<A;i++){
  int x=ix(i),y=iy(i);double edge=min({x,X-1-x,y,Y-1-y})*.1;
  if(edge<.80)grid[i].via=-1;
  for(int w=0;w<NK;w++)if(edge<.5+widths[w]/2)for(int l=0;l<3;l++)grid[i].occ[l][w]=-1;
 }
 int k,n,g,l;double x,y,a,d,r,h;string ref;
 while(cin>>k&&k){cin>>n>>g>>l>>x>>y>>a>>d>>r>>ref>>h;obstacle(k,n,g,l,x,y,a,d,r,ref,h);}
 vector<pair<int,int>>order;
 while(cin>>n){
  auto &v=nets[n];v.n=n;cin>>v.pri>>v.wide>>v.pl>>v.name;
  if(v.groups.size()<2)continue;
  int pr=v.pri;
  if(v.pri==60&&v.groups.size()>3)pr=52;
  order.push_back({pr,n});
 }
 sort(order.begin(),order.end());
 for(auto [pr,n]:order){
  auto &net=nets[n];
  auto schedule=[&](int g){queuework.push_back(works.size());works.push_back({n,g});};
  if(net.pl){
   for(auto &[i,p]:net.groups)if(p.pad&&!p.pts.empty()&&!p.plane){
    if(net.pl==2&&ix(p.pts[0])>=1900&&iy(p.pts[0])>500)continue;
    schedule(i);
   }
  }else schedule(0);
 }
 for(roundno=0;roundno<=0&&!queuework.empty();roundno++){
  int left=queuework.size();cerr<<"round "<<roundno<<" active "<<left<<"\n";
  while(left--){
  owner=queuework.front();queuework.pop_front();int n=works[owner].net;
  Net&net=nets[n];auto parts=net.groups;
  vector<int> ids;
  for(auto&[i,p]:parts)if(p.pad&&!p.pts.empty())ids.push_back(i);
  of.str("");of.clear();int initial=done;rip.clear();
  if(net.pl){
   Part tmp;
   connect(net,parts[works[owner].group],tmp,true);
  }else{
  vector<Join> edges;
  for(int i:ids)for(int j:ids)if(i<j){
   int span=INF;
   for(int u:parts[i].pts)for(int v:parts[j].pts)span=min(span,len(u,v,0)+(u/A!=v/A?350:0));
   edges.push_back({i,j,span});
  }
  sort(edges.begin(),edges.end(),[](Join a,Join b){return a.d<b.d;});
  map<int,int> leader;for(int i:ids)leader[i]=i;
  set<pair<int,int>>attempted;for(auto [i,j,e]:edges){
   int u=leader[i],v=leader[j];if(u==v)continue;
   if(parts[u].pts.size()>parts[v].pts.size())swap(u,v);
   if(!attempted.insert(minmax(u,v)).second)continue;int prev=done;connect(net,parts[u],parts[v],false);
   if(prev==done)continue;
   for(auto& [i,root]:leader)if(root==u)root=v;
   auto&dest=parts[v];dest.pts.insert(dest.pts.end(),parts[u].pts.begin(),parts[u].pts.end());
   dest.refs+=parts[u].refs;
  }
 }
  bool ok=done-initial>=(net.pl?1:int(ids.size())-1);
  works[owner].path=of.str();
  if(!ok&&roundno<2){queuework.push_back(owner);works[owner].ver++;works[owner].path.clear();}
  for(int q:rip){
   if(q==owner)continue;
   works[q].ver++;works[q].path.clear();
   queuework.push_back(q);
  }
  }
  ofstream result("routed.dat");for(auto&x:works)result<<x.path;
  cerr<<"pending "<<queuework.size()<<" stamps "<<stamps.size()<<"\n";
 }
 cerr<<"joins "<<done<<" failed attempts "<<fail<<" searches "<<job<<"\n";
}
