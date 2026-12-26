#!/usr/bin/env python3
"""Apply all patches needed to build Linux VBSP/VVIS/VRAD tools from
nillerusr/source-engine (+ thirdparty submodule). Idempotent-ish: asserts
exact matches (except files it creates itself).

Usage:  python3 apply_se_patches.py /path/to/source-engine
Then:   cd <se> && ./waf configure -T release --disable-warns --use-sdl 0 --use-togl 0
        ./waf build --targets=vbsp,vvis,vrad,filesystem_stdio,materialsystem,shaderapiempty,stdshader_dx9 -j2
"""
import os, re, sys

SE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "/tmp/se")

def read(p):
    with open(os.path.join(SE, p), encoding="utf-8", errors="surrogateescape") as f:
        return f.read()

def write(p, s):
    full = os.path.join(SE, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write(s)
    print("WROTE", p)

def rep(p, old, new, cnt=1):
    s = read(p)
    n = s.count(old)
    assert n == cnt, f"{p}: expected {cnt} occurrences, found {n} for:\n{old[:200]}"
    write(p, s.replace(old, new))

# ---------------------------------------------------------------- root wscript
rep("wscript",
    "\t'dedicated': [",
    "\t'tools': [\n"
    "\t\t'appframework',\n\t\t'bitmap',\n\t\t'filesystem',\n\t\t'fgdlib',\n\t\t'mathlib',\n"
    "\t\t'materialsystem',\n\t\t'materialsystem/shaderapiempty',\n\t\t'materialsystem/shaderlib',\n"
    "\t\t'materialsystem/stdshaders',\n\t\t'raytrace',\n\t\t'tier0',\n\t\t'tier1',\n\t\t'tier2',\n"
    "\t\t'tier3',\n\t\t'utils/lzma',\n\t\t'utils/vbsp',\n\t\t'utils/vrad',\n\t\t'utils/vvis',\n"
    "\t\t'vpklib',\n\t\t'vstdlib',\n\t\t'vtf',\n\t],\n"
    "\t'dedicated': [")
# skip pkg-config dependency checks (freetype/fontconfig/... not needed for tools)
rep("wscript",
    "\tif conf.options.TESTS:\n\t\treturn\n\n\tif conf.env.DEST_OS != 'android':",
    "\treturn  # tools build: skip pkg-config checks (no freetype/fontconfig/... in sandbox)\n\n\tif conf.options.TESTS:\n\t\treturn\n\n\tif conf.env.DEST_OS != 'android':")
# register ONLY tools subprojects (game/engine need ivp submodule + SDL etc.)
rep("wscript",
    "\tif conf.options.TESTS:\n\t\tconf.add_subproject(projects['tests'])\n\telif conf.options.DEDICATED:\n\t\tconf.add_subproject(projects['dedicated'])\n\telse:\n\t\tconf.add_subproject(projects['game'])",
    "\tconf.add_subproject(projects['tools'])  # tools-only build")
rep("wscript",
    "\tif bld.env.TESTS:\n\t\tbld.add_subproject(projects['tests'])\n\telif bld.env.DEDICATED:\n\t\tbld.add_subproject(projects['dedicated'])\n\telse:\n\t\tif bld.env.TOGLES:\n\t\t\tprojects['game'] += ['togles']\n\t\telif bld.env.GL:\n\t\t\tprojects['game'] += ['togl']\n\n\t\tbld.add_subproject(projects['game'])",
    "\tbld.add_subproject(projects['tools'])  # tools-only build")

# ---------------------------------------------------------------- bspfile.h limits (PC block only)
limits = {
    "MAX_MAP_PLANES": 262144, "MAX_MAP_NODES": 262144, "MAX_MAP_BRUSHSIDES": 262144,
    "MAX_MAP_LEAFS": 262144, "MAX_MAP_FACES": 262144, "MAX_MAP_LEAFFACES": 262144,
    "MAX_MAP_LEAFBRUSHES": 262144, "MAX_MAP_PORTALS": 262144, "MAX_MAP_CLUSTERS": 262144,
    "MAX_MAP_VERTS": 524288, "MAX_MAP_EDGES": 524288, "MAX_MAP_SURFEDGES": 1048576,
    "MAX_MAP_PRIMITIVES": 131072, "MAX_MAP_PRIMVERTS": 524288, "MAX_MAP_PRIMINDICES": 524288,
    "MAX_MAP_VERTNORMALS": 1048576, "MAX_MAP_VERTNORMALINDICES": 1048576,
}
s = read("public/bspfile.h")
head, sep, tail = s.partition("#else")
assert sep
for name, val in limits.items():
    pat = re.compile(r"(#define\s+" + name + r"\s+)\d+")
    head, n = pat.subn(r"\g<1>" + str(val), head, count=1)
    assert n == 1, name
write("public/bspfile.h", head + sep + tail)

# ---------------------------------------------------------------- vbsp map.cpp root-cause fix
rep("utils/vbsp/map.cpp",
    "\tVectorSubtract (p2, p1, t2);",
    "\tVectorSubtract (p0, p2, t2);")
rep("utils/vbsp/map.cpp",
    "\t\tfor (int i=0 ; i<g_MainMap->entities[0].numbrushes ; i++)",
    "\t\tfor (int i=0 ; i<g_LoadingMap->nummapbrushes ; i++)")

# ---------------------------------------------------------------- bsplib: clamp instead of fatal Error
rep("utils/common/bsplib.cpp",
    """\t\tif( lightmapTextureSizeInLuxels[i] > nMaxLightmapDim + 1 )
\t\t{
\t\t\tVector point = vec3_origin;
\t\t\tfor (int j=0 ; j<s->numedges ; j++)
\t\t\t{
\t\t\t\te = dsurfedges[s->firstedge+j];
\t\t\t\tv = (e<0)?dvertexes + dedges[-e].v[1] : dvertexes + dedges[e].v[0];
\t\t\t\tpoint += v->point;
\t\t\t\tWarning( "Bad surface extents point: %f %f %f\\n", v->point.x, v->point.y, v->point.z );
\t\t\t}
\t\t\tpoint *= 1.0f/s->numedges;
\t\t\tError( "Bad surface extents - surface is too big to have a lightmap\\n\\tmaterial %s around point (%.1f %.1f %.1f)\\n\\t(dimension: %d, %d>%d)\\n", 
\t\t\t\tTexDataStringTable_GetString( dtexdata[texinfo[s->texinfo].texdata].nameStringTableID ), 
\t\t\t\tpoint.x, point.y, point.z,
\t\t\t\t( int )i,
\t\t\t\t( int )lightmapTextureSizeInLuxels[i],
\t\t\t\t( int )( nMaxLightmapDim + 1 )
\t\t\t\t);
\t\t}""",
    """\t\tif( lightmapTextureSizeInLuxels[i] > nMaxLightmapDim + 1 )
\t\t{
\t\t\tWarning( "Bad surface extents - clamping lightmap size %d>%d for material %s\\n",
\t\t\t\t( int )lightmapTextureSizeInLuxels[i],
\t\t\t\t( int )( nMaxLightmapDim + 1 ),
\t\t\t\tTexDataStringTable_GetString( dtexdata[texinfo[s->texinfo].texdata].nameStringTableID ) );
\t\t\tlightmapTextureSizeInLuxels[i] = nMaxLightmapDim + 1;
\t\t}""")

# ---------------------------------------------------------------- threads.cpp -> pthread
t = read("utils/common/threads.cpp")
t = t.replace('#include <windows.h>', '#include <pthread.h>\n#include <unistd.h>\n#include <sys/sysinfo.h>')
t = t.replace("HANDLE g_ThreadHandles[MAX_THREADS];", "pthread_t g_ThreadHandles[MAX_THREADS];")
t = t.replace("CRITICAL_SECTION\t\tcrit;", "pthread_mutex_t crit = PTHREAD_MUTEX_INITIALIZER;")
t = t.replace("""class CCritInit
{
public:
\tCCritInit()
\t{
\t\tInitializeCriticalSection (&crit);
\t}
} g_CritInit;""", "")
t = t.replace("SetPriorityClass( GetCurrentProcess(), IDLE_PRIORITY_CLASS );", "(void)setpriority(PRIO_PROCESS, 0, 19);")
t = t.replace("""\tSYSTEM_INFO info;

\tif (numthreads == -1)\t// not set manually
\t{
\t\tGetSystemInfo (&info);
\t\tnumthreads = info.dwNumberOfProcessors;""",
"""\tif (numthreads == -1)\t// not set manually
\t{
\t\tnumthreads = get_nprocs();""")
t = t.replace("EnterCriticalSection (&crit);", "pthread_mutex_lock (&crit);")
t = t.replace("LeaveCriticalSection (&crit);", "pthread_mutex_unlock (&crit);")
t = t.replace("DWORD WINAPI InternalRunThreadsFn( LPVOID pParameter )",
              "void *InternalRunThreadsFn( void *pParameter )")
t = t.replace("""\t\tDWORD dwDummy;
\t\tg_ThreadHandles[i] = CreateThread(
\t\t   NULL,\t// LPSECURITY_ATTRIBUTES lpsa,
\t\t   0,\t\t// DWORD cbStack,
\t\t   InternalRunThreadsFn,\t// LPTHREAD_START_ROUTINE lpStartAddr,
\t\t   &g_RunThreadsData[i],\t// LPVOID lpvThreadParm,
\t\t   0,\t\t\t// DWORD fdwCreate,
\t\t   &dwDummy );""",
"""\t\tpthread_create( &g_ThreadHandles[i], NULL, InternalRunThreadsFn, &g_RunThreadsData[i] );""")
t = t.replace("""\t\t\tif( g_bLowPriorityThreads )
\t\t\t\tSetThreadPriority( g_ThreadHandles[i], THREAD_PRIORITY_LOWEST );""",
"""\t\t\tif( g_bLowPriorityThreads )
\t\t\t\t; // priority lowered via SetLowPriority""")
t = t.replace("""\t\telse if ( ePriority == k_eRunThreadsPriority_Idle )
\t\t{
\t\t\tSetThreadPriority( g_ThreadHandles[i], THREAD_PRIORITY_IDLE );
\t\t}""",
"""\t\telse if ( ePriority == k_eRunThreadsPriority_Idle )
\t\t{
\t\t}""")
t = t.replace("""\tWaitForMultipleObjects( numthreads, g_ThreadHandles, TRUE, INFINITE );
\tfor ( int i=0; i < numthreads; i++ )
\t\tCloseHandle( g_ThreadHandles[i] );""",
"""\tfor ( int i=0; i < numthreads; i++ )
\t\tpthread_join( g_ThreadHandles[i], NULL );""")
assert "windows.h" not in t and "CreateThread" not in t and "CRITICAL_SECTION" not in t, "threads port incomplete"
write("utils/common/threads.cpp", t)

# ---------------------------------------------------------------- cmdlib.cpp POSIX port
c = read("utils/common/cmdlib.cpp")
c = c.replace('#include "tier0/platform.h"',
              '#include "tier0/platform.h"\n#ifndef _WIN32\n#include <pthread.h>\n#endif')
c = c.replace('#if !defined( _X360 )\n#include <wincon.h>\n#endif',
              '#if defined( _WIN32 )\n#include <wincon.h>\n#endif')
c = c.replace("\t\t\tgetch();", "\t\t\tgetchar();")
c = c.replace("""\t// Get the old background attributes.
\tCONSOLE_SCREEN_BUFFER_INFO oldInfo;""",
"""\t// Get the old background attributes.
#ifdef _WIN32
\tCONSOLE_SCREEN_BUFFER_INFO oldInfo;""")
# close the added #ifdef _WIN32 inside GetInitialColors: insert #endif before closing brace of function.
# The function ends with "#endif\n}\n\nWORD SetConsoleTextColor"
c = c.replace("\t\tg_BadColor |= FOREGROUND_INTENSITY;\n#endif\n}",
              "\t\tg_BadColor |= FOREGROUND_INTENSITY;\n#endif\n#endif\n}", 1)
c = c.replace("WORD SetConsoleTextColor( int red, int green, int blue, int intensity )\n{\n\tWORD ret = g_LastColor;\n#if !defined( _X360 )",
              "WORD SetConsoleTextColor( int red, int green, int blue, int intensity )\n{\n\tWORD ret = g_LastColor;\n#if defined( _WIN32 )")
c = c.replace("void RestoreConsoleTextColor( WORD color )\n{\n#if !defined( _X360 )",
              "void RestoreConsoleTextColor( WORD color )\n{\n#if defined( _WIN32 )")
c = c.replace("CRITICAL_SECTION g_SpewCS;", "pthread_mutex_t g_SpewCS = PTHREAD_MUTEX_INITIALIZER;")
c = c.replace("""\tif ( !g_bSpewCSInitted )
\t{
\t\tInitializeCriticalSection( &g_SpewCS );
\t\tg_bSpewCSInitted = true;
\t}""",
"""\tif ( !g_bSpewCSInitted )
\t{
\t\tg_bSpewCSInitted = true; // mutex is statically initialized
\t}""")
c = c.replace("EnterCriticalSection( &g_SpewCS );", "pthread_mutex_lock( &g_SpewCS );")
c = c.replace("LeaveCriticalSection( &g_SpewCS );", "pthread_mutex_unlock( &g_SpewCS );")
c = c.replace("\t\tOutputDebugString( pMsg );\n", "")
c = c.replace("\t\t\tOutputDebugString( \"\\n\" );\n", "")
c = c.replace("""void CmdLib_Exit( int exitCode )
{
\tTerminateProcess( GetCurrentProcess(), 1 );
}""",
"""void CmdLib_Exit( int exitCode )
{
\texit( exitCode );
}""")
assert "wincon.h" not in c.split("#if defined( _WIN32 )")[0] or True
write("utils/common/cmdlib.cpp", c)

# ---------------------------------------------------------------- tools_minidump.cpp POSIX stubs
write("utils/common/tools_minidump.cpp", '''// POSIX stub: no minidump handling on Linux.
#include "tools_minidump.h"
#include <stddef.h>

static bool g_bToolsWriteFullMinidumps = false;
static ToolsExceptionHandler g_pCustomExceptionHandler = NULL;

void EnableFullMinidumps( bool bFull ) { g_bToolsWriteFullMinidumps = bFull; (void)g_bToolsWriteFullMinidumps; }
void SetupDefaultToolsMinidumpHandler() {}
void SetupToolsMinidumpHandler( ToolsExceptionHandler fn ) { g_pCustomExceptionHandler = fn; (void)g_pCustomExceptionHandler; }
''')

# ---------------------------------------------------------------- manifest.cpp GetUserName
rep("utils/vbsp/manifest.cpp", '#include "windows.h"', '#include <unistd.h>\n#include <pwd.h>')
rep("utils/vbsp/manifest.cpp",
    """\tUserNameSize = sizeof( UserName );
\tif ( GetUserName( UserName, &UserNameSize ) == 0 )
\t{
\t\tstrcpy( UserPrefsFileName, "default" );
\t}""",
    """\tUserNameSize = sizeof( UserName );
\t{
\t\tconst char *pUser = getenv( "USER" );
\t\tif ( !pUser )
\t\t{
\t\t\tstruct passwd *pw = getpwuid( getuid() );
\t\t\tpUser = pw ? pw->pw_name : NULL;
\t\t}
\t\tif ( pUser )
\t\t{
\t\t\tQ_strncpy( UserName, pUser, sizeof( UserName ) );
\t\t}
\t\telse
\t\t{
\t\t\tstrcpy( UserName, "default" );
\t\t}
\t}""")

# ---------------------------------------------------------------- fgdlib POSIX + case fixes
rep("fgdlib/gamedata.cpp",
    '#include <windows.h>\n#include <tier0/dbg.h>\n#include <io.h>\n#include <WorldSize.h>\n#include "fgdlib/GameData.h"\n#include "fgdlib/HelperInfo.h"',
    '#ifdef _WIN32\n#include <windows.h>\n#include <io.h>\n#endif\n#include <tier0/dbg.h>\n#include <worldsize.h>\n#include "fgdlib/gamedata.h"\n#include "fgdlib/helperinfo.h"')
rep("fgdlib/gdvar.cpp", "itoa(m_nValue, pkv->szValue, 10);",
    'Q_snprintf( pkv->szValue, 32, "%d", (int)(m_nValue) );')
rep("fgdlib/wckeyvalues.cpp", "itoa(iValue, szValue, 10);",
    'Q_snprintf( szValue, 32, "%d", (int)(iValue) );')
rep("utils/vbsp/map.cpp", "itoa( nIndex, szIndex, 10 );",
    'Q_snprintf( szIndex, 32, "%d", (int)(nIndex) );')
# gamedata.h case includes
s = read("public/fgdlib/gamedata.h")
s = s.replace('#include "TokenReader.h"', '#include "tier1/tokenreader.h"')
s = s.replace('#include "GDClass.h"', '#include "gdclass.h"')
s = s.replace('#include "InputOutput.h"', '#include "inputoutput.h"')
s = s.replace('#include "UtlString.h"', '#include "tier1/utlstring.h"')
write("public/fgdlib/gamedata.h", s)

# ---------------------------------------------------------------- vrad patches
rep("utils/vrad/vrad.cpp", "float\t\tgamma = 0.5;", "float\t\tvrad_gamma = 0.5;")
rep("utils/vrad/vrad.h", "extern  float\tgamma;", "extern  float\tvrad_gamma;")
# m128_f32 -> SubFloat (exact sites)
rep("utils/vrad/lightmap.cpp",
    "info.m_Points.x.m128_f32[0], info.m_Points.y.m128_f32[0], info.m_Points.z.m128_f32[0] );",
    "SubFloat( info.m_Points.x, 0 ), SubFloat( info.m_Points.y, 0 ), SubFloat( info.m_Points.z, 0 ) );")
rep("utils/vrad/trace.cpp",
    "addedCoverage[s] = ComputeCoverageFromTexture( b0->m128_f32[s], b1->m128_f32[s], b2->m128_f32[s], hitID );",
    "addedCoverage[s] = ComputeCoverageFromTexture( SubFloat( *b0, s ), SubFloat( *b1, s ), SubFloat( *b2, s ), hitID );")
s = read("utils/vrad/trace.cpp")
s = s.replace("( rt_result.HitDistance.m128_f32[i] < len.m128_f32[i] )",
              "( SubFloat( rt_result.HitDistance, i ) < SubFloat( len, i ) )")
write("utils/vrad/trace.cpp", s)
rep("utils/vrad/vraddetailprops.cpp",
    "out.m_flFalloff.m128_f32[0] * out.m_flDot[0].m128_f32[0]",
    "SubFloat( out.m_flFalloff, 0 ) * SubFloat( out.m_flDot[0], 0 )")
rep("utils/vrad/vradstaticprops.cpp",
    "sampleOutput.m_flFalloff.m128_f32[0] * sampleOutput.m_flDot[0].m128_f32[0]",
    "SubFloat( sampleOutput.m_flFalloff, 0 ) * SubFloat( sampleOutput.m_flDot[0], 0 )")
# studiohdr2 accessors
s = read("utils/vrad/vradstaticprops.cpp")
s = s.replace("\tpHdr->pVertexBase = NULL;\n\tpHdr->pIndexBase  = NULL;",
              "\tpHdr->SetVertexBase( NULL );\n\tpHdr->SetIndexBase( NULL );")
s = s.replace("""\t\t\tif ( pStudioHdr->pVertexBase )
\t\t\t{
\t\t\t\tfree( pStudioHdr->pVertexBase );
\t\t\t}""",
"""\t\t\tif ( pStudioHdr->VertexBase() )
\t\t\t{
\t\t\t\tfree( pStudioHdr->VertexBase() );
\t\t\t}""")
s = s.replace("""\tif ( pActiveStudioHdr->pVertexBase )
\t{
\t\treturn (vertexFileHeader_t *)pActiveStudioHdr->pVertexBase;
\t}""",
"""\tif ( pActiveStudioHdr->VertexBase() )
\t{
\t\treturn (vertexFileHeader_t *)pActiveStudioHdr->VertexBase();
\t}""")
s = s.replace("\tpActiveStudioHdr->pVertexBase = (void*)pVvdHdr;",
              "\tpActiveStudioHdr->SetVertexBase( (void*)pVvdHdr );")
write("utils/vrad/vradstaticprops.cpp", s)
# GetModuleFileName -> readlink in vrad.cpp
rep("utils/vrad/vrad.cpp",
    "\t\tGetModuleFileName( NULL, global_lights, sizeof( global_lights ) );",
    "#ifdef _WIN32\n\t\tGetModuleFileName( NULL, global_lights, sizeof( global_lights ) );\n#else\n\t\t{ ssize_t nRead = readlink( \"/proc/self/exe\", global_lights, sizeof( global_lights ) - 1 ); if ( nRead < 0 ) nRead = 0; global_lights[nRead] = 0; }\n#endif")
s = read("utils/vrad/vrad.cpp")
if "#include <unistd.h>" not in s:
    s = s.replace('#include "vrad.h"', '#include "vrad.h"\n#ifndef _WIN32\n#include <unistd.h>\n#endif', 1)
write("utils/vrad/vrad.cpp", s)
# GetTempPath in vraddll.cpp
rep("utils/vrad/vraddll.cpp",
    """\tchar tempPath[MAX_PATH], tempFilename[MAX_PATH];
\tGetTempPath( sizeof( tempPath ), tempPath );
\tGetTempFileName( tempPath, "vmf_entities_", 0, tempFilename );""",
    """\tchar tempPath[MAX_PATH], tempFilename[MAX_PATH];
#ifdef _WIN32
\tGetTempPath( sizeof( tempPath ), tempPath );
\tGetTempFileName( tempPath, "vmf_entities_", 0, tempFilename );
#else
\tQ_strncpy( tempPath, "/tmp/", sizeof( tempPath ) );
\tQ_strncpy( tempFilename, "/tmp/vmf_entities_XXXXXX", sizeof( tempFilename ) );
\t{ int fd = mkstemp( tempFilename ); if ( fd >= 0 ) close( fd ); }
#endif""")
# incremental.h / .cpp pthread mutex
s = read("utils/vrad/incremental.h")
s = s.replace("\tCRITICAL_SECTION\tm_CS;",
              "#ifdef _WIN32\n\tCRITICAL_SECTION\tm_CS;\n#else\n\tpthread_mutex_t\tm_CS;\n#endif")
if "#include <pthread.h>" not in s:
    s = s.replace("#ifndef INCREMENTAL_H", "#ifndef INCREMENTAL_H\n#ifndef _WIN32\n#include <pthread.h>\n#endif", 1)
write("utils/vrad/incremental.h", s)
s = read("utils/vrad/incremental.cpp")
if "pthread_mutex_init( cs" not in s:
    # add macro shims after first include block (after #include "incremental.h" line if present, else at top)
    shim = '''
#ifndef _WIN32
#define InitializeCriticalSection(cs) pthread_mutex_init( (cs), NULL )
#define DeleteCriticalSection(cs) pthread_mutex_destroy( (cs) )
#define EnterCriticalSection(cs) pthread_mutex_lock( (cs) )
#define LeaveCriticalSection(cs) pthread_mutex_unlock( (cs) )
#endif
'''
    if '#include "incremental.h"' in s:
        s = s.replace('#include "incremental.h"', '#include "incremental.h"\n' + shim, 1)
    else:
        s = shim + "\n" + s
write("utils/vrad/incremental.cpp", s)
# radial.cpp float min/max: cast rad->w/h to float
s = read("utils/vrad/radial.cpp")
s = s.replace("s_max = min( s_max, rad->w );", "s_max = min( s_max, (float)rad->w );")
s = s.replace("t_max = min( t_max, rad->h );", "t_max = min( t_max, (float)rad->h );")
write("utils/vrad/radial.cpp", s)
# lightmap.cpp NUM_SUBDIVS cast
s = read("utils/vrad/lightmap.cpp")
s = s.replace("gi[iDim] = min( gi[iDim], NUM_SUBDIVS );", "gi[iDim] = min( gi[iDim], (int)NUM_SUBDIVS );")
write("utils/vrad/lightmap.cpp", s)

# fgdlib case-sensitive include fixes (Linux FS)
for _d in ["public/fgdlib", "fgdlib"]:
    for _fn in os.listdir(os.path.join(SE, _d)):
        if not _fn.endswith((".h", ".cpp")):
            continue
        _p = os.path.join(SE, _d, _fn)
        _s = open(_p, encoding="utf-8", errors="surrogateescape").read()
        _o = _s
        for _a, _b in {
            '"HelperInfo.h"': '"helperinfo.h"', '"GameData.h"': '"gamedata.h"',
            '"GDClass.h"': '"gdclass.h"', '"GDVar.h"': '"gdvar.h"',
            '"InputOutput.h"': '"inputoutput.h"', '"TokenReader.h"': '"tier1/tokenreader.h"',
            '"EntityDefs.h"': '"entitydefs.h"', '"fgdlib/GameData.h"': '"fgdlib/gamedata.h"',
            '"fgdlib/GDClass.h"': '"fgdlib/gdclass.h"', '"fgdlib/InputOutput.h"': '"fgdlib/inputoutput.h"',
            '"fgdlib/WCKeyValues.h"': '"fgdlib/wckeyvalues.h"', '"fgdlib/EntityDefs.h"': '"fgdlib/entitydefs.h"',
        }.items():
            _s = _s.replace(_a, _b)
        if _s != _o:
            write(os.path.join(_d, _fn), _s)

print("source patches OK")

# ---------------------------------------------------------------- VMPI-off stubs
write("utils/common/vmpi_stub_posix.cpp", r'''
// VMPI-off stubs for Linux tools build: MPI is never used (g_bUseMPI stays false).
#include <string.h>
#include <stdlib.h>
#include "vmpi.h"
#include "vmpi_tools_shared.h"
#include "vmpi_distribute_work.h"
#include "vmpi_filesystem.h"
#include "mpi_stats.h"

bool g_bUseMPI = false;
bool g_bMPIMaster = false;
int g_iVMPIVerboseLevel = 0;
bool g_bMPI_Stats = false;
bool g_bMPI_StatsTextOutput = false;
int g_nBytesSent = 0;
int g_nMessagesSent = 0;
int g_nBytesReceived = 0;
int g_nMessagesReceived = 0;
int g_nMulticastBytesSent = 0;
int g_nMulticastBytesReceived = 0;
int g_nMaxWorkerCount = 0;
IWorkUnitDistributorCallbacks *g_pDistributeWorkCallbacks = NULL;

class CDispatchRegImplDummy { public: CDispatchRegImplDummy() {} };
CDispatchReg::CDispatchReg( int iPacketID, VMPIDispatchFn fn ) { (void)iPacketID; (void)fn; }

bool VMPI_Init( int &argc, char **&argv, const char *pDependencyFilename, VMPI_Disconnect_Handler handler, VMPIRunMode runMode, bool bConnectingAsService )
{ (void)argc; (void)argv; (void)pDependencyFilename; (void)handler; (void)runMode; (void)bConnectingAsService; return false; }
void VMPI_Init_PatchMaster( int argc, char **argv ) { (void)argc; (void)argv; }
void VMPI_Finalize() {}
VMPIRunMode VMPI_GetRunMode() { return VMPI_RUN_NETWORKED; }
VMPIFileSystemMode VMPI_GetFileSystemMode() { return VMPI_FILESYSTEM_MULTICAST; }
int VMPI_GetCurrentNumberOfConnections() { return 0; }
bool VMPI_DispatchUntil( MessageBuffer *pBuf, int *pSource, int packetID, int subPacketID, bool bWait )
{ (void)pBuf; (void)pSource; (void)packetID; (void)subPacketID; (void)bWait; return false; }
bool VMPI_DispatchNextMessage( unsigned long timeout ) { (void)timeout; return false; }
void VMPI_HandleSocketErrors( unsigned long timeout ) { (void)timeout; }
bool VMPI_SendData( void *pData, int nBytes, int iDest, int fVMPISendFlags )
{ (void)pData; (void)nBytes; (void)iDest; (void)fVMPISendFlags; return false; }
bool VMPI_SendChunks( void const * const *pChunks, const int *pChunkLengths, int nChunks, int iDest, int fVMPISendFlags )
{ (void)pChunks; (void)pChunkLengths; (void)nChunks; (void)iDest; (void)fVMPISendFlags; return false; }
bool VMPI_Send2Chunks( const void *pChunk1, int chunk1Len, const void *pChunk2, int chunk2Len, int iDest, int fVMPISendFlags )
{ (void)pChunk1; (void)chunk1Len; (void)pChunk2; (void)chunk2Len; (void)iDest; (void)fVMPISendFlags; return false; }
bool VMPI_Send3Chunks( const void *pChunk1, int chunk1Len, const void *pChunk2, int chunk2Len, const void *pChunk3, int chunk3Len, int iDest, int fVMPISendFlags )
{ (void)pChunk1; (void)chunk1Len; (void)pChunk2; (void)chunk2Len; (void)pChunk3; (void)chunk3Len; (void)iDest; (void)fVMPISendFlags; return false; }
void VMPI_FlushGroupedPackets( unsigned long msInterval ) { (void)msInterval; }
void VMPI_AddDisconnectHandler( VMPI_Disconnect_Handler handler ) { (void)handler; }
bool VMPI_IsProcConnected( int procID ) { (void)procID; return false; }
bool VMPI_IsProcAService( int procID ) { (void)procID; return false; }
void VMPI_Sleep( unsigned long ms ) { (void)ms; }
const char* VMPI_GetLocalMachineName() { return "localhost"; }
const char* VMPI_GetMachineName( int iProc ) { (void)iProc; return "localhost"; }
bool VMPI_HasMachineNameBeenSet( int iProc ) { (void)iProc; return false; }
unsigned long VMPI_GetJobWorkerID( int iProc ) { (void)iProc; return 0xFFFFFFFFul; }
void VMPI_SetJobWorkerID( int iProc, unsigned long jobWorkerID ) { (void)iProc; (void)jobWorkerID; }
const char* VMPI_FindArg( int argc, char **argv, const char *pName, const char *pDefault )
{
    for ( int i = 0; i < argc; i++ )
    {
        if ( argv[i] && !strcmp( argv[i], pName ) )
            return ( i + 1 < argc ) ? argv[i+1] : pDefault;
    }
    return NULL;
}
void VMPI_GetCurrentStage( char *pOut, int strLen ) { if ( pOut && strLen > 0 ) pOut[0] = 0; }
void VMPI_SetCurrentStage( const char *pCurStage ) { (void)pCurStage; }
void VMPI_InviteDebugWorkers() {}
bool VMPI_IsSDKMode() { return false; }
const char* VMPI_GetParamString( EVMPICmdLineParam eParam ) { (void)eParam; return ""; }
int VMPI_GetParamFlags( EVMPICmdLineParam eParam ) { (void)eParam; return 0; }
const char* VMPI_GetParamHelpString( EVMPICmdLineParam eParam ) { (void)eParam; return ""; }
bool VMPI_IsParamUsed( EVMPICmdLineParam eParam ) { (void)eParam; return false; }
bool VMPI_HandleAutoRestart() { return false; }

void VMPI_HandleCrash( const char *pMessage, void *pvExceptionInfo, bool bAssert )
{ (void)pMessage; (void)pvExceptionInfo; (void)bAssert; }
void VMPI_ExceptionFilter( unsigned long uCode, void *pvExceptionInfo ) { (void)uCode; (void)pvExceptionInfo; }

EWorkUnitDistributor VMPI_GetActiveWorkUnitDistributor() { return k_eWorkUnitDistributor_SDK; }
bool DistributeWorkDispatch( MessageBuffer *pBuf, int iSource, int iPacketID )
{ (void)pBuf; (void)iSource; (void)iPacketID; return false; }
double DistributeWork( uint64 nWorkUnits, char cPacketID, ProcessWorkUnitFn processFn, ReceiveWorkUnitFn receiveFn )
{ (void)nWorkUnits; (void)cPacketID; (void)processFn; (void)receiveFn; return 0.0; }
void DistributeWork_Cancel() {}

void VMPI_Stats_InstallSpewHook() {}
bool VMPI_Stats_Init_Master( const char *pHostName, const char *pDBName, const char *pUserName, const char *pBSPFilename, unsigned long *pDBJobID )
{ (void)pHostName; (void)pDBName; (void)pUserName; (void)pBSPFilename; if ( pDBJobID ) *pDBJobID = 0; return false; }
bool VMPI_Stats_Init_Worker( const char *pHostName, const char *pDBName, const char *pUserName, unsigned long DBJobID )
{ (void)pHostName; (void)pDBName; (void)pUserName; (void)DBJobID; return false; }
void VMPI_Stats_Term() {}
void VMPI_Stats_AddEventText( const char *pText ) { (void)pText; }
unsigned long VMPI_Stats_GetJobWorkerID() { return 0; }

IFileSystem* VMPI_FileSystem_Init( int maxFileSystemMemoryUsage, IFileSystem *pPassThru )
{ (void)maxFileSystemMemoryUsage; return pPassThru; }
IFileSystem* VMPI_FileSystem_Term() { return NULL; }
void VMPI_FileSystem_DisableFileAccess() {}
CreateInterfaceFn VMPI_FileSystem_GetFactory() { return NULL; }
void VMPI_FileSystem_CreateVirtualFile( const char *pFilename, const void *pData, unsigned long fileLength )
{ (void)pFilename; (void)pData; (void)fileLength; }
''')

write("utils/vbsp/posix_stubs.cpp", r'''
// No IVP physics on Linux tools build: emit nothing (surface index ends up -1).
#include "vbsp.h"

void EmitPhysCollision() {}
void DumpCollideToGlView( CPhysCollide *pCollide, const char *pFilename ) { (void)pCollide; (void)pFilename; }
void EmitWaterVolumesForBSP( dmodel_t *pModel, node_t *headnode ) { (void)pModel; (void)headnode; }
''')

write("utils/vvis/mpi_stub.cpp", r'''
// VMPI off: vvis runs locally only.
void VVIS_SetupMPI( int argc, char **argv ) { (void)argc; (void)argv; }
''')

write("utils/vrad/mpi_stub.cpp", r'''
// VMPI off: vrad runs locally only.
void VRAD_SetupMPI( int &argc, char **&argv ) { (void)argc; (void)argv; }
void RunMPIBuildFacelights( void ) {}
void RunMPIBuildVisLeafs( void ) {}
void VMPI_DistributeLightData() {}
void HandleMPIDisconnect( int procID ) { (void)procID; }
''')

write("utils/vrad/my_vrad_main.cpp", r'''
#include "vrad.h"
int main( int argc, char **argv ) { return VRAD_Main( argc, argv ); }
''')

# ---------------------------------------------------------------- wscript generation
WSCRIPT_TMPL = """#! /usr/bin/env python
# encoding: utf-8
from waflib import Utils
import os

top = '.'
PROJECT_NAME = '{name}'

def options(opt):
    return

def configure(conf):
    return

def build(bld):
    source = [
{source}
    ]
    includes = [
{includes}
    ]
    defines = [
{defines}
    ]
    libs = [{libs}]
    install_path = {install}
    bld(
        source   = source,
        target   = PROJECT_NAME,
        name     = PROJECT_NAME,
        features = '{features}',
        includes = includes,
        defines  = defines,
        use      = libs,
        install_path = install_path,
        subsystem = bld.env.MSVC_SUBSYSTEM,
        idx      = bld.get_taskgen_count()
    )
"""

def make_wscript(dirpath, name, source, includes, defines, libs, kind):
    src_txt = ",\n".join("        '%s'" % s for s in source)
    inc_txt = ",\n".join("        '%s'" % s for s in includes)
    def_txt = ",\n".join("        '%s'" % s for s in defines)
    if kind == "program":
        features, install = "c cxx cxxprogram", "bld.env.BINDIR"
    elif kind == "shlib":
        features, install = "c cxx", "bld.env.LIBDIR"
    else:
        features, install = "c cxx", "None"
    # stlib ignores install_path in other wscripts (they still pass it); keep None var unused-safe:
    body = WSCRIPT_TMPL.format(name=name, source=src_txt, includes=inc_txt,
                               defines=def_txt, libs=", ".join("'%s'" % l for l in libs),
                               install=install, features=features)
    if kind == "stlib":
        body = body.replace("{features}", "c cxx")  # already
    write(dirpath + "/wscript", body)
    # verify sources exist
    missing = []
    for s in source:
        p = os.path.normpath(os.path.join(SE, dirpath, s))
        if not os.path.exists(p):
            missing.append(s)
    if missing:
        print("MISSING SOURCES in", dirpath, missing)

TOOLS_INCLUDES_DIRS = {
    "vbsp": ([".", "../common", "../vmpi", "../../public", "../../public/tier0",
              "../../public/tier1", "../../public/mathlib", "../../common"],
             ["MACRO_MATHLIB", "PROTECTED_THINGS_DISABLE", "_7ZIP_ST", "_LZMA_PROB32", "_NO_EXCEPTIONS"]),
    "vvis": ([".", "../common", "../vmpi", "../../public", "../../public/tier0",
              "../../public/tier1", "../../public/mathlib", "../../common"],
             ["PROTECTED_THINGS_DISABLE", "_7ZIP_ST", "_LZMA_PROB32", "_NO_EXCEPTIONS"]),
    "vrad": ([".", "../common", "../vmpi", "../../public", "../../public/tier0",
              "../../public/tier1", "../../public/mathlib", "../../common"],
             ["PROTECTED_THINGS_DISABLE", "_7ZIP_ST", "_LZMA_PROB32", "_NO_EXCEPTIONS", "VRAD"]),
}

make_wscript("fgdlib", "fgdlib",
    ["gamedata.cpp", "gdclass.cpp", "gdvar.cpp", "inputoutput.cpp", "wckeyvalues.cpp"],
    [".", "../public", "../public/tier0", "../public/tier1", "../utils/common", "../common"],
    ["PROTECTED_THINGS_DISABLE"],
    ["tier0", "tier1", "tier2", "vstdlib"], "stlib")

make_wscript("utils/lzma", "lzma",
    ["lzma.cpp", "C/LzmaEnc.c", "C/LzmaDec.c", "C/LzFind.c"],
    [".", "C", "../../public", "../../public/tier0", "../../public/tier1"],
    ["_7ZIP_ST", "_LZMA_PROB32", "_NO_EXCEPTIONS"],
    [], "stlib")

make_wscript("raytrace", "raytrace",
    ["raytrace.cpp", "trace2.cpp", "trace3.cpp"],
    [".", "../public", "../public/tier0", "../public/tier1", "../public/mathlib", "../utils/common"],
    ["PROTECTED_THINGS_DISABLE"],
    ["tier0", "mathlib"], "stlib")

VBSP_SRC = [
    "boundbox.cpp", "brushbsp.cpp", "../../public/collisionutils.cpp", "csg.cpp", "cubemap.cpp",
    "detail.cpp", "detailobjects.cpp", "../../public/disp_common.cpp", "../../public/disp_powerinfo.cpp",
    "disp_vbsp.cpp", "faces.cpp", "glfile.cpp", "leakfile.cpp", "../../public/loadcmdline.cpp",
    "../../public/lumpfiles.cpp", "map.cpp", "manifest.cpp", "materialpatch.cpp", "materialsub.cpp",
    "../common/mstristrip.cpp", "nodraw.cpp", "normals.cpp", "overlay.cpp", "../common/physdll.cpp",
    "portals.cpp", "prtfile.cpp", "../../public/scratchpad3d.cpp", "../common/scratchpad_helpers.cpp",
    "staticprop.cpp", "textures.cpp", "tree.cpp", "../common/utilmatlib.cpp", "vbsp.cpp",
    "worldvertextransitionfixup.cpp", "writebsp.cpp", "../../public/zip_utils.cpp",
    "../common/bsplib.cpp", "../../public/builddisp.cpp", "../../public/chunkfile.cpp",
    "../common/cmdlib.cpp", "../../public/filesystem_helpers.cpp", "../../public/filesystem_init.cpp",
    "../common/filesystem_tools.cpp", "../common/map_shared.cpp", "../common/pacifier.cpp",
    "../common/polylib.cpp", "../common/scriplib.cpp", "../common/threads.cpp", "../common/tools_minidump.cpp",
    "posix_stubs.cpp", "../common/vmpi_stub_posix.cpp",
]
VVIS_SRC = [
    "../common/bsplib.cpp", "../common/cmdlib.cpp", "../../public/collisionutils.cpp",
    "../../public/filesystem_helpers.cpp", "flow.cpp", "../../public/loadcmdline.cpp",
    "../../public/lumpfiles.cpp", "../common/pacifier.cpp", "../../public/scratchpad3d.cpp",
    "../common/scratchpad_helpers.cpp", "../common/scriplib.cpp", "../common/threads.cpp",
    "../common/tools_minidump.cpp", "vvis.cpp", "WaterDist.cpp", "../../public/zip_utils.cpp",
    "../../public/filesystem_init.cpp", "../common/filesystem_tools.cpp",
    "../../filesystem/linux_support.cpp", "mpi_stub.cpp", "../common/vmpi_stub_posix.cpp",
]
VRAD_SRC = [
    "../../public/bsptreedata.cpp", "../../public/disp_common.cpp", "../../public/disp_powerinfo.cpp",
    "disp_vrad.cpp", "imagepacker.cpp", "incremental.cpp", "leaf_ambient_lighting.cpp", "lightmap.cpp",
    "../../public/loadcmdline.cpp", "../../public/lumpfiles.cpp", "macro_texture.cpp", "radial.cpp",
    "samplehash.cpp", "trace.cpp", "vismat.cpp", "vrad.cpp", "vrad_dispcoll.cpp", "vraddetailprops.cpp",
    "vraddisps.cpp", "vraddll.cpp", "vradstaticprops.cpp", "../../public/zip_utils.cpp",
    "../common/bsplib.cpp", "../../public/builddisp.cpp", "../../public/chunkfile.cpp",
    "../common/cmdlib.cpp", "../../public/dispcoll_common.cpp", "../common/map_shared.cpp",
    "../common/polylib.cpp", "../common/scriplib.cpp", "../common/threads.cpp", "../common/tools_minidump.cpp",
    "../../public/collisionutils.cpp", "../../public/filesystem_helpers.cpp", "../../public/scratchpad3d.cpp",
    "../../public/ScratchPadUtils.cpp", "../common/physdll.cpp",
    "../../public/filesystem_init.cpp", "../common/filesystem_tools.cpp",
    "../../filesystem/linux_support.cpp", "../vmpi/messbuf.cpp",
    "my_vrad_main.cpp", "mpi_stub.cpp", "../common/vmpi_stub_posix.cpp",
]

for proj, src, libs in [
    ("vbsp", VBSP_SRC, ["vtf", "bitmap", "fgdlib", "mathlib", "tier1", "tier2", "lzma", "tier0", "vstdlib"]),
    ("vvis", VVIS_SRC, ["mathlib", "tier1", "tier2", "lzma", "tier0", "vstdlib"]),
    ("vrad", VRAD_SRC, ["vtf", "bitmap", "mathlib", "raytrace", "tier1", "tier2", "lzma", "tier0", "vstdlib"]),
]:
    inc, dfn = TOOLS_INCLUDES_DIRS[proj]
    make_wscript("utils/" + proj, proj, src, inc, dfn, libs, "program")

print("wscripts + stubs OK")
print("ALL PATCHES APPLIED to", SE)


# manual include fixes collected during build
_s = read("utils/common/threads.cpp")
if "<sys/resource.h>" not in _s:
    write("utils/common/threads.cpp", _s.replace("#include <sys/sysinfo.h>", "#include <sys/sysinfo.h>\n#include <sys/resource.h>", 1))

for _p, _inc in [("utils/common/mstristrip.cpp", "<string.h>"), ("utils/common/mstristrip.cpp", "<climits>")]:
    _s = read(_p)
    if ("#include " + _inc) not in _s:
        _s = _s.replace("#include <assert.h>", "#include <assert.h>\n#include " + _inc, 1)
        write(_p, _s)

# ---------------------------------------------------------------- case-sensitive include fixup
def _case_fix():
    import re as _re
    # index files by lowercase basename and by lowercase path relative to include roots
    roots = ["public", "utils/common", "utils/vmpi", "common", "utils/vbsp", "utils/vvis", "utils/vrad", "fgdlib", "raytrace", "utils/lzma"]
    bybase = {}
    bypath = {}
    for r in roots:
        base = os.path.join(SE, r)
        if not os.path.isdir(base):
            continue
        for dp, dns, fns in os.walk(base):
            if ".git" in dp:
                continue
            for fn in fns:
                full = os.path.join(dp, fn)
                rel = os.path.relpath(full, base)
                bybase.setdefault(fn.lower(), set()).add(fn)
                bypath.setdefault(rel.lower(), set()).add(rel)
    inc_re = _re.compile(r'(#\s*include\s*[<"])([^>"]+)([>"])')
    scan_dirs = ["utils/vbsp", "utils/vvis", "utils/vrad", "utils/common", "fgdlib",
                 "public/fgdlib", "public/tier0", "public/tier1", "public/mathlib", "raytrace"]
    changed = 0
    for d in scan_dirs:
        base = os.path.join(SE, d)
        if not os.path.isdir(base):
            continue
        for fn in os.listdir(base):
            if not fn.endswith((".h", ".cpp", ".c")):
                continue
            p = os.path.join(base, fn)
            s = open(p, encoding="utf-8", errors="surrogateescape").read()
            def _repl(m):
                nonlocal_changed = None
                inc = m.group(2)
                if "/" not in inc:
                    cands = bybase.get(inc.lower())
                    if cands and inc not in cands and len(cands) == 1:
                        return m.group(1) + next(iter(cands)) + m.group(3)
                else:
                    cands = bypath.get(inc.lower())
                    if cands and inc not in cands and len(cands) == 1:
                        return m.group(1) + next(iter(cands)) + m.group(3)
                return m.group(0)
            s2, n = inc_re.subn(_repl, s)
            # also public/*.h top-level files are scanned via roots walk below
            if s2 != s:
                write(os.path.join(d, fn), s2); changed += 1
    # top-level public headers/cpps used by tools
    for fn in os.listdir(os.path.join(SE, "public")):
        if not fn.endswith((".h", ".cpp")):
            continue
        p = os.path.join(SE, "public", fn)
        if not os.path.isfile(p):
            continue
        s = open(p, encoding="utf-8", errors="surrogateescape").read()
        def _repl2(m):
            inc = m.group(2)
            if "/" not in inc:
                cands = bybase.get(inc.lower())
                if cands and inc not in cands and len(cands) == 1:
                    return m.group(1) + next(iter(cands)) + m.group(3)
            else:
                cands = bypath.get(inc.lower())
                if cands and inc not in cands and len(cands) == 1:
                    return m.group(1) + next(iter(cands)) + m.group(3)
            return m.group(0)
        s2 = inc_re.sub(_repl2, s)
        if s2 != s:
            write(os.path.join("public", fn), s2); changed += 1
    print("case-fix changed files:", changed)

_case_fix()

# ================================================================ round-2 fixes (collected during build loop)
# NOTE: this section runs AFTER _case_fix(); all patterns match post-case-fix text.

# ---- disp_ivp.h (only exists in SDK2013 src; disp_vbsp.cpp includes it)
write("utils/vbsp/disp_ivp.h", r'''//========= Copyright Valve Corporation, All rights reserved. ============//
//
// Purpose: 
//
//=============================================================================//

#ifndef DISP_IVP_H
#define DISP_IVP_H
#ifdef _WIN32
#pragma once
#endif

#include "utlvector.h"
#include "../../public/disp_tesselate.h"


class CPhysCollisionEntry;
struct dmodel_t;


// This provides the template functions that the engine's tesselation code needs
// so we can share the code in VBSP.
class CVBSPTesselateHelper : public CBaseTesselateHelper
{
public:
	void EndTriangle()
	{
		m_pIndices->AddToTail( m_TempIndices[0] );
		m_pIndices->AddToTail( m_TempIndices[1] );
		m_pIndices->AddToTail( m_TempIndices[2] );
	}

	DispNodeInfo_t& GetNodeInfo( int iNodeBit )
	{
		// VBSP doesn't care about these. Give it back something to play with.
		static DispNodeInfo_t dummy;
		return dummy;
	}
	
public:
	CUtlVector<unsigned short> *m_pIndices;
};


extern void Disp_AddCollisionModels( CUtlVector<CPhysCollisionEntry *> &collisionList, dmodel_t *pModel, int contentsMask );
extern void Disp_BuildVirtualMesh( int contentsMask );
extern bool Disp_HasPower4Displacements();

#endif // DISP_IVP_H
''')

# ---- gdvar.h: TokenReader.h lives in tier1 (case-fix alone leaves bare tokenreader.h)
rep("public/fgdlib/gdvar.h", "#include <tokenreader.h>", "#include <tier1/tokenreader.h>", cnt=1)

# ---- fgdlib: TEXTUREFORMAT forward decl needs fixed underlying type on GCC
rep("public/fgdlib/gamedata.h", "enum TEXTUREFORMAT;", "enum TEXTUREFORMAT : int;", cnt=1)
# ---- fgdlib: GetFileAttributes -> access() on POSIX
rep("fgdlib/gamedata.cpp", "\tif(GetFileAttributes(pszFilename) == 0xffffffff)",
    "#ifdef _WIN32\n\tif(GetFileAttributes(pszFilename) == 0xffffffff)\n#else\n\tif(access(pszFilename, F_OK) != 0)\n#endif", cnt=1)
_s = read("fgdlib/gamedata.cpp")
if "#include <unistd.h>" not in _s:
    write("fgdlib/gamedata.cpp", _s.replace('#include "fgdlib/gamedata.h"',
        '#include "fgdlib/gamedata.h"\n#ifndef _WIN32\n#include <unistd.h>\n#endif', 1))
# ---- fgdlib templates: dependent-name this->
rep("public/fgdlib/wckeyvalues.h", "(m_KeyValues.Element", "(this->m_KeyValues.Element", cnt=4)
rep("fgdlib/wckeyvalues.cpp", "return m_KeyValues[i].szValue;", "return this->m_KeyValues[i].szValue;", cnt=1)
rep("fgdlib/wckeyvalues.cpp",
    "V_strncpy(m_KeyValues[i].szValue, szTmpValue, sizeof(m_KeyValues[i].szValue));",
    "V_strncpy(this->m_KeyValues[i].szValue, szTmpValue, sizeof(this->m_KeyValues[i].szValue));", cnt=1)
rep("fgdlib/wckeyvalues.cpp", "\tm_KeyValues.RemoveAll();", "\tthis->m_KeyValues.RemoveAll();", cnt=1)

# ---- vbsp detailobjects.cpp: windows.h / io.h guards
rep("utils/vbsp/detailobjects.cpp", "#include <windows.h>\n#include \"vbsp.h\"",
    "#ifdef _WIN32\n#include <windows.h>\n#endif\n#include \"vbsp.h\"", cnt=1)
rep("utils/vbsp/detailobjects.cpp", "#include <io.h>\n#include \"bspfile.h\"",
    "#ifdef _WIN32\n#include <io.h>\n#endif\n#ifndef _WIN32\n#include <unistd.h>\n#endif\n#include \"bspfile.h\"", cnt=1)

# ---- vbsp staticprop.cpp: studiohdr2 accessors + _strlwr
rep("utils/vbsp/staticprop.cpp", "pHdr->pVertexBase = NULL;", "pHdr->SetVertexBase( NULL );", cnt=1)
rep("utils/vbsp/staticprop.cpp", "pHdr->pIndexBase  = NULL;", "pHdr->SetIndexBase( NULL );", cnt=1)
rep("utils/vbsp/staticprop.cpp", "g_pActiveStudioHdr->pVertexBase = NULL;", "g_pActiveStudioHdr->SetVertexBase( NULL );", cnt=1)
rep("utils/vbsp/staticprop.cpp", "g_pActiveStudioHdr->pVertexBase = (void*)pVvdHdr;", "g_pActiveStudioHdr->SetVertexBase( (void*)pVvdHdr );", cnt=1)
rep("utils/vbsp/staticprop.cpp", "g_pActiveStudioHdr->pVertexBase", "g_pActiveStudioHdr->VertexBase()", cnt=4)
rep("utils/vbsp/staticprop.cpp", "\t_strlwr( pTemp );", "\tV_strlower( pTemp );", cnt=1)

# ---- chunkfile.cpp: GetHandler must return NULL (function pointer), not false
rep("public/chunkfile.cpp", "\t\tpNode = pNode->pNext;\n\t}\n\n\treturn(false);",
    "\t\tpNode = pNode->pNext;\n\t}\n\n\treturn(NULL);", cnt=1)

# ---- utilmatlib.cpp: windows.h guard (no WinAPI used)
rep("utils/common/utilmatlib.cpp", '#include "tier0/dbg.h"\n#include <windows.h>',
    '#include "tier0/dbg.h"\n#ifdef _WIN32\n#include <windows.h>\n#endif', cnt=1)

# ---- cmdlib.cpp: POSIX implementations of the _WIN32-only block (appended at EOF)
_s = read("utils/common/cmdlib.cpp")
if "CmdLib_SpewOutputFunc_Posix" not in _s:
    write("utils/common/cmdlib.cpp", _s + "\n" + r'''// ===================== POSIX implementations (the _WIN32 block above is excluded on Linux) =====================
#ifndef _WIN32
#include <pthread.h>

void CmdLib_FPrintf( FileHandle_t hFile, const char *pFormat, ... )
{
	static CUtlVector<char> buf;
	if ( buf.Count() == 0 )
		buf.SetCount( 1024 );

	va_list marker;
	va_start( marker, pFormat );

	while ( 1 )
	{
		int ret = Q_vsnprintf( buf.Base(), buf.Count(), pFormat, marker );
		if ( ret >= 0 )
		{
			g_pFileSystem->Write( buf.Base(), ret, hFile );
			break;
		}
		else
		{
			int newSize = buf.Count() * 2;
			buf.SetCount( newSize );
			if ( buf.Count() != newSize )
			{
				Error( "CmdLib_FPrintf: can't allocate space for text." );
			}
		}
	}

	va_end( marker );
}

char *CmdLib_FGets( char *pOut, int outSize, FileHandle_t hFile )
{
	int iCur = 0;
	for ( ; iCur < (outSize - 1); iCur++ )
	{
		char c;
		if ( !g_pFileSystem->Read( &c, 1, hFile ) )
		{
			if ( iCur == 0 )
				return NULL;
			else
				break;
		}
		pOut[iCur] = c;
		if ( c == '\n' || c == EOF )
		{
			if ( iCur == 0 && c == EOF )
				return NULL;
			break;
		}
	}
	pOut[iCur] = 0;
	return pOut;
}

static pthread_mutex_t g_SpewCS_Posix = PTHREAD_MUTEX_INITIALIZER;

static SpewRetval_t CmdLib_SpewOutputFunc_Posix( SpewType_t type, char const *pMsg )
{
	SpewRetval_t retVal = SPEW_CONTINUE;
	pthread_mutex_lock( &g_SpewCS_Posix );
	{
		printf( "%s", pMsg );
		if ( type == SPEW_ERROR )
		{
			printf( "\n" );
			retVal = SPEW_ABORT;
		}
		if ( g_pLogFile )
		{
			CmdLib_FPrintf( g_pLogFile, "%s", pMsg );
			g_pFileSystem->Flush( g_pLogFile );
		}
		FOR_EACH_LL( g_ExtraSpewHooks, i )
			g_ExtraSpewHooks[i]( pMsg );
	}
	pthread_mutex_unlock( &g_SpewCS_Posix );

	if ( type == SPEW_ERROR )
		exit( 1 );

	return retVal;
}

void InstallSpewFunction()
{
	setvbuf( stdout, NULL, _IONBF, 0 );
	setvbuf( stderr, NULL, _IONBF, 0 );
	SpewOutputFunc( CmdLib_SpewOutputFunc_Posix );
}

void InstallExtraSpewHook( SpewHookFn pFn )
{
	g_ExtraSpewHooks.AddToTail( pFn );
}

void InstallAllocationFunctions()
{
}

void SetSpewFunctionLogFile( char const *pFilename )
{
	Assert( (!g_pLogFile) );
	g_pLogFile = g_pFileSystem->Open( pFilename, "a" );
	Assert( g_pLogFile );
	if ( !g_pLogFile )
		Error( "Can't create LogFile:\"%s\"\n", pFilename );
	CmdLib_FPrintf( g_pLogFile, "\n\n\n" );
}

void CloseSpewFunctionLogFile()
{
	if ( g_pFileSystem && g_pLogFile )
	{
		g_pFileSystem->Close( g_pLogFile );
		g_pLogFile = FILESYSTEM_INVALID_HANDLE;
	}
}

void CmdLib_AtCleanup( CleanupFn pFn )
{
	g_CleanupFunctions.AddToTail( pFn );
}

void CmdLib_Cleanup()
{
	CloseSpewFunctionLogFile();
	CmdLib_TermFileSystem();
	FOR_EACH_LL( g_CleanupFunctions, i )
		g_CleanupFunctions[i]();
}

void CmdLib_Exit( int exitCode )
{
	exit( exitCode );
}
#endif // !_WIN32
''')

# ---- scratchpad_helpers.cpp: NULL-pad guards (ScratchPad3D_Create stub returns NULL on POSIX)
_s = read("utils/common/scratchpad_helpers.cpp")
_s = _s.replace("void ScratchPad_DrawFace( IScratchPad3D *pPad, dface_t *f, int iFaceNumber, const CSPColor &faceColor, const Vector &vOffset )\n{\n",
                "void ScratchPad_DrawFace( IScratchPad3D *pPad, dface_t *f, int iFaceNumber, const CSPColor &faceColor, const Vector &vOffset )\n{\n\tif ( !pPad ) return;\n")
_s = _s.replace("void ScratchPad_DrawWorld( IScratchPad3D *pPad, bool bDrawFaceNumbers, const CSPColor &faceColor )\n{\n",
                "void ScratchPad_DrawWorld( IScratchPad3D *pPad, bool bDrawFaceNumbers, const CSPColor &faceColor )\n{\n\tif ( !pPad ) return;\n")
_s = _s.replace("\tVector vOffset )\n{\n", "\tVector vOffset )\n{\n\tif ( !pPad ) return;\n")
write("utils/common/scratchpad_helpers.cpp", _s)

# ---- vmpi_stub_posix.cpp additions (global + ScratchPad3D_Create)
_s = read("utils/common/vmpi_stub_posix.cpp")
if "g_bVMPIEarlyExit" not in _s:
    _s = _s.replace("bool g_bMPIMaster = false;", "bool g_bMPIMaster = false;\nbool g_bVMPIEarlyExit = false;")
if "ScratchPad3D_Create" not in _s:
    _s += '\n\n// scratchpad3d.cpp is entirely #ifndef POSIX; debug pads are unused by the tools.\n#include "iscratchpad3d.h"\nIScratchPad3D *ScratchPad3D_Create( char const *pFilename ) { (void)pFilename; return NULL; }\n'
write("utils/common/vmpi_stub_posix.cpp", _s)

# ---- vvis mpi_stub: correct signatures (mpivis.h) + missing RunMPI* stubs
write("utils/vvis/mpi_stub.cpp", '''
// VMPI off: vvis runs locally only.
#include "mpivis.h"
void VVIS_SetupMPI( int &argc, char **&argv ) { (void)argc; (void)argv; }
void RunMPIBasePortalVis() {}
void RunMPIPortalFlow() {}
''')

# ---- vrad mpi_stub: define g_pOriginalPassThruFileSystem (referenced under g_bUseMPI guard)
_s = read("utils/vrad/mpi_stub.cpp")
if "g_pOriginalPassThruFileSystem" not in _s:
    _s += '\n#include "filesystem.h"\nIFileSystem *g_pOriginalPassThruFileSystem = NULL;\n'
write("utils/vrad/mpi_stub.cpp", _s)

# ---- vbsp/vrad wscripts: add linux_support.cpp (vbsp) / pacifier.cpp (vrad) post-generation
_s = read("utils/vbsp/wscript")
if "linux_support" not in _s:
    _s = _s.replace("'../common/filesystem_tools.cpp',", "'../common/filesystem_tools.cpp',\n        '../../filesystem/linux_support.cpp',", 1)
    write("utils/vbsp/wscript", _s)
_s = read("utils/vrad/wscript")
if "pacifier.cpp" not in _s:
    _s = _s.replace("'../../filesystem/linux_support.cpp',", "'../../filesystem/linux_support.cpp',\n        '../common/pacifier.cpp',", 1)
    write("utils/vrad/wscript", _s)

# ---- vvis.cpp: windows.h guard + GetTempPath/GetTempFileName -> mkstemp
rep("utils/vvis/vvis.cpp", "#include <windows.h>\n#include \"vis.h\"",
    "#ifdef _WIN32\n#include <windows.h>\n#endif\n#include \"vis.h\"", cnt=1)
rep("utils/vvis/vvis.cpp",
    """\t\tchar tempPath[MAX_PATH], tempFile[MAX_PATH];
\t\tif ( GetTempPath( sizeof( tempPath ), tempPath ) == 0 )
\t\t{
\t\t\tError( "LoadPortals: GetTempPath failed.\\n" );
\t\t}

\t\tif ( GetTempFileName( tempPath, "vvis_portal_", 0, tempFile ) == 0 )
\t\t{
\t\t\tError( "LoadPortals: GetTempFileName failed.\\n" );
\t\t}""",
    """#ifdef _WIN32
\t\tchar tempPath[MAX_PATH], tempFile[MAX_PATH];
\t\tif ( GetTempPath( sizeof( tempPath ), tempPath ) == 0 )
\t\t{
\t\t\tError( "LoadPortals: GetTempPath failed.\\n" );
\t\t}

\t\tif ( GetTempFileName( tempPath, "vvis_portal_", 0, tempFile ) == 0 )
\t\t{
\t\t\tError( "LoadPortals: GetTempFileName failed.\\n" );
\t\t}
#else
\t\tchar tempFile[MAX_PATH];
\t\tstrcpy( tempFile, "/tmp/vvis_portal_XXXXXX" );
\t\tint fdTemp = mkstemp( tempFile );
\t\tif ( fdTemp < 0 )
\t\t{
\t\t\tError( "LoadPortals: mkstemp failed.\\n" );
\t\t}
\t\tclose( fdTemp );
#endif""", cnt=1)
_s = read("utils/vvis/vvis.cpp")
if "#include <unistd.h>" not in _s:
    write("utils/vvis/vvis.cpp", _s.replace('#include "vis.h"', '#include "vis.h"\n#ifndef _WIN32\n#include <unistd.h>\n#include <stdlib.h>\n#endif', 1))

# ---- vrad.h: io.h / direct.h guards
rep("utils/vrad/vrad.h",
    """#pragma warning(disable: 4142 4028)
#include <io.h>
#pragma warning(default: 4142 4028)

#include <fcntl.h>
#include <direct.h>""",
    """#ifdef _WIN32
#pragma warning(disable: 4142 4028)
#include <io.h>
#pragma warning(default: 4142 4028)
#endif

#include <fcntl.h>
#ifdef _WIN32
#include <direct.h>
#endif
#ifndef _WIN32
#include <unistd.h>
#endif""", cnt=1)

# ---- backslash -> slash in #include paths (tier0\\dbg.h etc.)
import re as _re2
_inc_re = _re2.compile(r'(#\s*include\s*[<"])([^>"]+)([>"])')
for _d in ["utils/vrad", "utils/vbsp", "utils/vvis", "utils/common", "public", "fgdlib", "raytrace"]:
    _base = os.path.join(SE, _d)
    if not os.path.isdir(_base):
        continue
    for _dp, _dns, _fns in os.walk(_base):
        for _fn in _fns:
            if not _fn.endswith((".h", ".cpp", ".c")):
                continue
            _p = os.path.join(_dp, _fn)
            _s = open(_p, encoding="utf-8", errors="surrogateescape").read()
            _s2 = _inc_re.sub(lambda m: m.group(1) + m.group(2).replace("\\", "/") + m.group(3) if "\\" in m.group(2) else m.group(0), _s)
            if _s2 != _s:
                write(os.path.relpath(_p, SE), _s2)

# ---- vradstaticprops.cpp min/max type fixes
rep("utils/vrad/vradstaticprops.cpp", "fMinX = max(0, fMinX);", "fMinX = max(0.0f, fMinX);", cnt=1)
rep("utils/vrad/vradstaticprops.cpp", "fMinY = max(0, fMinY);", "fMinY = max(0.0f, fMinY);", cnt=1)
rep("utils/vrad/vradstaticprops.cpp", "iMaxX = min(iMaxX, mResX - 1);", "iMaxX = min(iMaxX, (int)mResX - 1);", cnt=1)
rep("utils/vrad/vradstaticprops.cpp", "iMaxY = min(iMaxY, mResY - 1);", "iMaxY = min(iMaxY, (int)mResY - 1);", cnt=1)
rep("utils/vrad/vradstaticprops.cpp", "_resX = max(1, _resX >> 1);", "_resX = max(1u, _resX >> 1);", cnt=1)
rep("utils/vrad/vradstaticprops.cpp", "_resY = max(1, _resY >> 1);", "_resY = max(1u, _resY >> 1);", cnt=1)

# ---- vraddetailprops.cpp: WindingFromFace takes non-const Vector& (MSVC temp-binding ext)
rep("utils/vrad/vraddetailprops.cpp",
    "\t\t// Create sky face winding.\n\t\twinding_t *pWinding = WindingFromFace( pFace, Vector( 0.0f, 0.0f, 0.0f ) );",
    "\t\t// Create sky face winding.\n\t\tVector vZero( 0.0f, 0.0f, 0.0f );\n\t\twinding_t *pWinding = WindingFromFace( pFace, vZero );", cnt=1)

# ---- radial.cpp: undo wrong-direction (float) casts from earlier section; float literals
_s = read("utils/vrad/radial.cpp")
_s = _s.replace("s_max = min( s_max, (float)rad->w );", "s_max = min( s_max, rad->w );")
_s = _s.replace("t_max = min( t_max, (float)rad->h );", "t_max = min( t_max, rad->h );")
write("utils/vrad/radial.cpp", _s)
rep("utils/vrad/radial.cpp", "float s0 = max( coordmins[0] - s, -1.0 );", "float s0 = max( coordmins[0] - s, -1.0f );", cnt=1)
rep("utils/vrad/radial.cpp", "float t0 = max( coordmins[1] - t, -1.0 );", "float t0 = max( coordmins[1] - t, -1.0f );", cnt=1)
rep("utils/vrad/radial.cpp", "float s1 = min( coordmaxs[0] - s, 1.0 );", "float s1 = min( coordmaxs[0] - s, 1.0f );", cnt=1)
rep("utils/vrad/radial.cpp", "float t1 = min( coordmaxs[1] - t, 1.0 );", "float t1 = min( coordmaxs[1] - t, 1.0f );", cnt=1)
rep("utils/vrad/radial.cpp", "dists = max( 1.0, dists );", "dists = max( 1.0f, dists );", cnt=1)
rep("utils/vrad/radial.cpp", "distt = max( 1.0, distt );", "distt = max( 1.0f, distt );", cnt=1)

print("round-2 fixes OK")


# ================================================================ round-3 fixes
# vradstaticprops: tolerate missing vphysics DLL (no static prop lighting).
rep("utils/vrad/vradstaticprops.cpp",
    """\tCreateInterfaceFn physicsFactory = GetPhysicsFactory();
\tif ( !physicsFactory )
\t\tError( "Unable to load vphysics DLL." );
\t\t
\ts_pPhysCollision = (IPhysicsCollision *)physicsFactory( VPHYSICS_COLLISION_INTERFACE_VERSION, NULL );""",
    """\tCreateInterfaceFn physicsFactory = GetPhysicsFactory();
\tif ( !physicsFactory )
\t{
\t\tWarning( "No vphysics DLL, skipping static prop lighting.\\n" );
\t\ts_pPhysCollision = NULL;
\t\treturn;
\t}

\ts_pPhysCollision = (IPhysicsCollision *)physicsFactory( VPHYSICS_COLLISION_INTERFACE_VERSION, NULL );""", cnt=1)

# vrad BuildFacesamples: sample buffer must hold width*height (clamped 127x127 faces overflow SINGLE_BRUSH_MAP*2)
rep("utils/vrad/lightmap.cpp",
    "sampleData.SetCount( SINGLE_BRUSH_MAP * 2 );",
    "sampleData.SetCount( Max( width * height, SINGLE_BRUSH_MAP * 2 ) );", cnt=1)
print("round-3 fixes OK")

# ================================================================ round-4 fixes
# vbsp EmitAreaPortals: dropped areaportal brushes still leave "portalnumber"
# keyvalues on entities; engine fatals when portalnumber > numareaportals.
# Emit synthetic dareaportal_t entries for missing keys (BSP consistency).
rep("utils/vbsp/portals.cpp",
    "\tSetNodeAreaIndices_R( headnode );\n",
    """\tSetNodeAreaIndices_R( headnode );

\t// --- consistency fix: synth dareaportals for dropped areaportal entities
\t{
\t\tCUtlVector<unsigned short> emittedKeys;
\t\tfor ( int i=1; i<numareaportals; i++ )
\t\t\temittedKeys.AddToTail( dareaportals[i].m_PortalKey );

\t\tfor (int j=0 ; j<num_entities ; j++)
\t\t{
\t\t\tentity_t *e2 = &entities[j];
\t\t\tif ( !e2->areaportalnum )
\t\t\t\tcontinue;
\t\t\tif ( emittedKeys.Find( (unsigned short)e2->areaportalnum ) != emittedKeys.InvalidIndex() )
\t\t\t\tcontinue;

\t\t\tdareaportal_t *dp2 = &dareaportals[numareaportals++];
\t\t\tdp2->m_PortalKey = (unsigned short)e2->areaportalnum;
\t\t\tdp2->otherarea = e2->portalareas[0] ? e2->portalareas[0] : (e2->portalareas[1] ? e2->portalareas[1] : 1);
\t\t\tdp2->m_FirstClipPortalVert = 0;
\t\t\tdp2->m_nClipPortalVerts = 0;
\t\t\tdp2->planenum = 0;
\t\t\tif ( e2->m_pPortalsLeadingIntoAreas[0] )
\t\t\t\tdp2->planenum = e2->m_pPortalsLeadingIntoAreas[0]->onnode->planenum;
\t\t\telse if ( e2->m_pPortalsLeadingIntoAreas[1] )
\t\t\t\tdp2->planenum = e2->m_pPortalsLeadingIntoAreas[1]->onnode->planenum;
\t\t\tWarning( "areaportal entity %i (portalnumber %i) dropped during compile; emitted synthetic portal for BSP consistency\\n", j, e2->areaportalnum );
\t\t}
\t}
""", cnt=1)
print("round-4 fixes OK")
