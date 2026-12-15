/* Collision topology for Princess Peach's Castle (stage 4): the original line
 * and joint counts, with every line mapped to one placeholder surface. The real
 * floors and walls come from the player's own disc, converted during setup by
 * tools/melee3d/build_peach_castle.py. The Sunshine maps do not use this table. */
static const float castle_points[][2]={{-1,-1},{-1,1},{1,1},{1,-1}};
static const unsigned short castle_triangles[][3]={{0,1,2},{0,2,3}};
static const RefSurface castle_surfaces[]={
    {castle_points,4,0.0f,1,0,-1,{-1.0f,1.0f},NULL,0,NULL,0,{0.0f,0.0f},castle_triangles,2},
};
static const short castle_lines[51]={0};
static const RefStage ref_stages[]={
    {4,1,51,15,castle_surfaces,castle_lines},
};
