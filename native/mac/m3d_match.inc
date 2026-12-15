/* Apply the retail rule conversion after the 32-seat roster has been filled.
 * No private desktop/game-creation path bypasses these settings. */
static int match_number(const char* key,int fallback,int low,int high) {
    const char* s=getenv(key);if(!s)return fallback;char* end;long v=strtol(s,&end,10);
    if(!*s||*end||v<low||v>high){fprintf(stderr,"M3D RULE FAIL %s\n",key);exit(2);}return (int)v;
}
int m3d_MatchCpuLevel(void){return match_number("MELEE3D_NATIVE_CPU_LEVEL",9,1,9);}
static void match_load(M3dSettings* out) {
    M3dSettings c;bmr_defaults(&c);
    const char* s=getenv("MELEE3D_NATIVE_PARTY");for(int i=0;s&&i<7;i++)if(!strcmp(s,bmr_modes[i]))c.v[BMR_MODE]=i;
    s=getenv("MELEE3D_NATIVE_ITEMS");for(int i=0;s&&i<6;i++)if(!strcmp(s,bmr_items[i]))c.v[BMR_ITEMS]=i;
    c.v[BMR_MINUTES]=match_number("MELEE3D_NATIVE_ROUND_SECONDS",300,0,5940)/60;
    static const char* const keys[]={"STOCKS","HANDICAP","DAMAGE_RATIO","STAGE_SELECTION","STOCK_MINUTES","FRIENDLY_FIRE","PAUSE","SCORE_DISPLAY","SD_PENALTY","CPU_LEVEL"};
    for(int i=BMR_STOCKS;i<=BMR_CPU;i++){char k[64];snprintf(k,sizeof k,"MELEE3D_NATIVE_%s",keys[i-BMR_STOCKS]);c.v[i]=match_number(k,c.v[i],bmr_low[i],bmr_high[i]);}
    s=getenv("MELEE3D_NATIVE_ITEM_MASK");if(s){char* end;unsigned long long n=strtoull(s,&end,10);if(!*s||*end||n>UINT32_MAX)exit(2);c.items=(uint32_t)n;}
    s=getenv("MELEE3D_NATIVE_HANDICAPS");if(s){for(int i=0;i<32;i++){char* end;long n=strtol(s,&end,10);if(end==s||n<1||n>9||(i<31?*end!=',':*end!=0))exit(2);c.handicap[i]=n;s=end+1;}}
    const int fields[]={BMR_GRAVITY,BMR_MOVE,BMR_SPEED};
    const char* const physics[]={"MELEE3D_NATIVE_GRAVITY","MELEE3D_NATIVE_MOVE_SPEED","MELEE3D_NATIVE_GAME_SPEED"};
    for(int i=0;i<3;i++){s=getenv(physics[i]);if(s){char* end;float v=strtof(s,&end);if(!*s||*end||!isfinite(v)||v*100<bmr_low[fields[i]]||v*100>bmr_high[fields[i]])exit(2);c.v[fields[i]]=(int)lroundf(v*100);}}
    *out=c;
}
void m3d_MatchSetup(StartMeleeData* start) {
    if(!getenv("MELEE3D_NATIVE_DELFINO"))return;
    M3dSettings c;match_load(&c);
    if(!m3d_MenuActive()){config=c;config_ready=1;}
    menu_retail(&c);
    /* Retail Auto uses a four-port nametag table. The expanded lobby owns
     * its 32 persisted handicap levels, using the same retail multipliers. */
    GameRules* r=gmMainLib_GetGameRules();int auto_handicap=r->handicap==1;
    if(auto_handicap)r->handicap=2;
    VsModeData* vs=calloc(1,sizeof *vs);if(!vs)abort();vs->start=*start;
    for(int i=0;i<32;i++)vs->start.players[i].handicap=c.handicap[i];
    gm_80167BC8(vs);*start=vs->start;free(vs);if(auto_handicap)r->handicap=1;
    const char* speed=getenv("MELEE3D_NATIVE_GAME_SPEED");if(speed){char* end;float v=strtof(speed,&end);if(!*speed||*end||!isfinite(v)||v<.5f||v>1.5f)exit(2);start->rules.game_speed=v;}
    for(int i=0;i<32;i++)if(start->players[i].slot_type==Gm_PKind_Cpu)start->players[i].cpu_level=c.v[BMR_CPU];
    fprintf(stderr,"M3D MATCH RULES kind=%u stocks=%d seconds=%u stock_minutes=%d handicap=%d damage=%.1f items=%d mask=%016llx pause=%u score=%u sd=%d cpu=%d stage_selection=%d\n",
        start->rules.match_kind,c.v[BMR_STOCKS],start->rules.time_limit,c.v[BMR_STOCK_MINUTES],c.v[BMR_HANDICAP],start->rules.x30,start->rules.item_freq,(unsigned long long)start->rules.x20,!start->rules.disable_pausing,start->rules.x3_0,start->rules.sd_penalty,c.v[BMR_CPU],c.v[BMR_STAGE]);
}
void m3d_MenuAutoHandicap(int winner,int loser,int runner_up) {
    if(!config_ready||config.v[BMR_HANDICAP]!=1||winner<0||loser<0||winner==loser)return;
    /* Retail's adjustment only reads first, second and last place. Compact
     * those seats into its four-port routine, then copy the adjusted levels
     * back to the expanded lobby. This preserves its boundary cases too. */
    MatchEnd* me=calloc(1,sizeof *me);if(!me)abort();
    for(int i=0;i<32;i++)me->player_standings[i].pkind=Gm_PKind_NA;
    int seats[3]={winner,loser,runner_up},count=runner_up>=0&&runner_up!=winner&&runner_up!=loser?3:2;
    u8 levels[4]={9,9,9,9};
    for(int i=0;i<count;i++){me->player_standings[i].pkind=Gm_PKind_Human;me->player_standings[i].is_small_loser=i==0?0:i==1?count-1:1;levels[i]=config.handicap[seats[i]];}
    fn_80169000(me,levels);free(me);
    for(int i=0;i<count;i++)config.handicap[seats[i]]=levels[i];
    fputs("M3D RULE AUTO levels=",stderr);
    for(int i=0;i<32;i++)fprintf(stderr,"%s%d",i?",":"",config.handicap[i]);fputc('\n',stderr);
    menu_save();
}
