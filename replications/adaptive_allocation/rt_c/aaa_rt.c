/* Adaptive Asset Allocation inside RealTest: momentum ranking and portfolio weights as a RealTest data function.

   The book's portfolio (Butler, Philbrick & Gordillo 2016, Fig 35.7) is: at each month's last close, keep the top
   five of ten funds by six-month return and weight them for the lowest expected swings (long-only minimum
   variance, 60-day covariance). RealTest cannot solve that optimisation itself; this library does, for any list
   of funds and any of the settings below, and hands the answers back to the script.

   SCRIPT SIDE (see aaa.rts beside this file)
     Inputs, as Data items defined BEFORE the item that calls the library:
       slot              which fund this symbol is, 1..N (0 for any other symbol)
       px_1 ... px_N     each fund's close with dividends added back, on the same dates for every symbol
                         (N = how many px_ items the script defines, up to MAX_FUNDS)
     Outputs: the calling item gets this fund's weight (0..1). The script may also define any of these items
     (each as 0 * C, before the call) and the library fills them; an item the script leaves out is skipped:
       aaa_rank          this fund's momentum rank at the last signal, 1 = best
       aaa_mom           this fund's return over the momentum window
       aaa_vol           this fund's volatility a year over the covariance window
       aaa_pick          1 if the fund is among the top N, else 0
       aaa_port_vol      the whole portfolio's expected volatility a year
       aaa_invested      the share of money invested (1 - cash)
       aaa_held          how many funds hold more than 0.05%
       aaa_signal        1 on the bar the new weights take effect, else 0
     Arguments: DllDataCalc("aaa", top_n, mom_days, cov_days, vol_days, mean_age, method, vol_target, every,
                            daily_risk); any argument left off takes the default in brackets:
       top_n       funds kept by momentum [5]
       mom_days    momentum window, trading days [126]
       cov_days    covariance window, trading days [60]
       vol_days    0, or: correlations over cov_days scaled by volatilities over the last vol_days [0]
       mean_age    0, or: weight the days in the covariance window so the average day is this old [0]
       method      1 minimum variance, 2 Varadi's MVA, 3 inverse volatility, 4 equal, 5 each fund sized to
                   daily_risk a day with no leverage [1]
       vol_target  0, or: scale all weights down (never up) to this annual volatility, e.g. 0.08 [0]
       every       0 monthly, 1 weekly [0]
       daily_risk  for method 5 [0.01]
     A signal is taken at the last bar of each month (or week); the weights take effect on the next bar, so the
     script trades them at that bar's close. Values are empty (NaN) until there is enough history.
     Error codes in the weight item: -1 a slot or px_ item is missing; -2 an argument is out of range.

   RealTest calls this once for every symbol, on several threads at once, so nothing here is shared or kept.
   Build with build.cmd. rtdll.h comes with RealTest, in its RTDLL folder. */

#include <math.h>
#include <stdio.h>
#include <string.h>
#include "rtdll.h"

#define MAX_FUNDS 32
#define MAX_TOP 12                  /* minimum variance tries every subset of the picks: 2^12 = 4,096 */
#define MAX_WINDOW 600             /* longest window, days: keeps the stack small on RealTest's threads */
#define YEAR 252.0
#define HELD 0.0005
#define WANTED_ITEM "aaa"

typedef struct {
    int top_n, mom_days, cov_days, vol_days, method, every;
    double mean_age, vol_target, daily_risk;
} Settings;

typedef struct {                    /* one signal's answers, for every fund */
    double weight[MAX_FUNDS], mom[MAX_FUNDS], vol[MAX_FUNDS];
    int rank[MAX_FUNDS], pick[MAX_FUNDS];
    double port_vol, invested;
    int held;
} Answer;


/* ---- small linear algebra ------------------------------------------------------------------------------------- */

/* Solves a x = b for an n x n system (a and b are overwritten). Returns 0 if the matrix is singular. */
static int solve(int n, double a[MAX_TOP][MAX_TOP], double b[MAX_TOP])
{
    int i, j, k;
    for (k = 0; k < n; ++k) {
        int best = k;
        for (i = k + 1; i < n; ++i)
            if (fabs(a[i][k]) > fabs(a[best][k]))
                best = i;
        if (fabs(a[best][k]) < 1e-300)
            return 0;
        if (best != k) {
            double t;
            for (j = 0; j < n; ++j) { t = a[k][j]; a[k][j] = a[best][j]; a[best][j] = t; }
            t = b[k]; b[k] = b[best]; b[best] = t;
        }
        for (i = k + 1; i < n; ++i) {
            double f = a[i][k] / a[k][k];
            for (j = k; j < n; ++j)
                a[i][j] -= f * a[k][j];
            b[i] -= f * b[k];
        }
    }
    for (i = n - 1; i >= 0; --i) {
        for (j = i + 1; j < n; ++j)
            b[i] -= a[i][j] * b[j];
        b[i] /= a[i][i];
    }
    return 1;
}

static double variance_of(int n, const double cov[MAX_TOP][MAX_TOP], const double w[MAX_TOP])
{
    double v = 0;
    int i, j;
    for (i = 0; i < n; ++i)
        for (j = 0; j < n; ++j)
            v += w[i] * cov[i][j] * w[j];
    return v;
}


/* ---- the weighing methods (each fills w[0..n-1] from the picks' covariance) --------------------------------- */

/* Long-only minimum variance, exactly: for every subset of the funds, the weights that minimise variance with
   the rest at zero are cov_S^-1 1 / (1' cov_S^-1 1); the answer is the lowest-variance subset whose weights are
   all >= 0. The best long-only portfolio is one of these, so nothing is approximated. */
static void min_variance(int n, const double cov[MAX_TOP][MAX_TOP], double w[MAX_TOP])
{
    double best = HUGE_VAL;
    unsigned mask;
    int i;
    for (i = 0; i < n; ++i)
        w[i] = 1.0 / n;
    for (mask = 1; mask < (1u << n); ++mask) {
        double a[MAX_TOP][MAX_TOP], x[MAX_TOP], full[MAX_TOP] = {0}, sum = 0, v;
        int idx[MAX_TOP], m = 0, j, ok = 1;
        for (i = 0; i < n; ++i)
            if (mask & (1u << i))
                idx[m++] = i;
        for (i = 0; i < m; ++i) {
            for (j = 0; j < m; ++j)
                a[i][j] = cov[idx[i]][idx[j]];
            x[i] = 1;
        }
        if (!solve(m, a, x))
            continue;
        for (i = 0; i < m; ++i)
            sum += x[i];
        if (sum <= 0)
            continue;
        for (i = 0; i < m; ++i) {
            full[idx[i]] = x[i] / sum;
            if (full[idx[i]] < -1e-12)
                ok = 0;
        }
        if (!ok)
            continue;
        v = variance_of(n, cov, full);
        if (v < best) {
            best = v;
            for (i = 0; i < n; ++i)
                w[i] = full[i] < 0 ? 0 : full[i];
        }
    }
}

static double normal_cdf(double z) { return 0.5 * erfc(-z / sqrt(2.0)); }

/* Varadi's Minimum Variance Algorithm (CSSA, April 2013, as in his spreadsheet). */
static void mva(int n, const double cov[MAX_TOP][MAX_TOP], double w[MAX_TOP])
{
    double avg[MAX_TOP], mean = 0, spread = 0, score_sum = 0, inv_sum = 0, total = 0, score[MAX_TOP];
    int i, j;
    for (i = 0; i < n; ++i) {
        avg[i] = 0;
        for (j = 0; j < n; ++j)
            avg[i] += cov[i][j] / n;
        mean += avg[i] / n;
    }
    for (i = 0; i < n && n > 1; ++i)
        spread += (avg[i] - mean) * (avg[i] - mean) / (n - 1);
    spread = sqrt(spread);
    for (i = 0; i < n; ++i) {
        score[i] = spread > 0 ? 1 - normal_cdf((avg[i] - mean) / spread) : 1;
        score_sum += score[i];
        inv_sum += 1 / cov[i][i];
    }
    for (i = 0; i < n; ++i) {
        w[i] = score[i] / score_sum * (1 / cov[i][i]) / inv_sum;
        total += w[i];
    }
    for (i = 0; i < n; ++i)
        w[i] /= total;
}

static void weigh(const Settings *s, int n, const double cov[MAX_TOP][MAX_TOP], double w[MAX_TOP])
{
    int i;
    double sum = 0;
    switch (s->method) {
    case 1: min_variance(n, cov, w); break;
    case 2: mva(n, cov, w); break;
    case 3:
        for (i = 0; i < n; ++i) sum += w[i] = 1 / sqrt(cov[i][i]);
        for (i = 0; i < n; ++i) w[i] /= sum;
        break;
    case 4: for (i = 0; i < n; ++i) w[i] = 1.0 / n; break;
    default:                                          /* 5: daily_risk a day each, 1/n of the money, no leverage */
        for (i = 0; i < n; ++i) sum += w[i] = s->daily_risk / sqrt(cov[i][i]) / n;
        for (i = 0; i < n; ++i) w[i] /= sum > 1 ? sum : 1;
    }
    if (s->vol_target > 0) {
        double vol = sqrt(variance_of(n, cov, w) * YEAR);
        if (vol > s->vol_target)
            for (i = 0; i < n; ++i) w[i] *= s->vol_target / vol;
    }
}


/* ---- measuring the window ------------------------------------------------------------------------------------- */

/* Covariance of the daily returns of all funds over the `s->cov_days` returns ending at row `at`, as numpy's cov
   computes it (unbiased; with mean_age, numpy's aweights formula). Returns 0 if a price is missing. */
static int covariance(const Settings *s, double *const px[], int funds, int at, double cov[MAX_FUNDS][MAX_FUNDS])
{
    double r[MAX_WINDOW][MAX_FUNDS], wt[MAX_WINDOW], mean[MAX_FUNDS], v1 = 0, v2 = 0, norm;
    int n = s->cov_days, k, i, j;
    for (k = 0; k < n; ++k) {
        int row = at - n + 1 + k;
        for (i = 0; i < funds; ++i) {
            double before = px[i][row - 1], now = px[i][row];
            if (!(before > 0) || !(now > 0))
                return 0;
            r[k][i] = now / before - 1;
        }
        wt[k] = s->mean_age > 0 ? pow(s->mean_age / (s->mean_age + 1), n - 1 - k) : 1;
        v1 += wt[k];
        v2 += wt[k] * wt[k];
    }
    for (i = 0; i < funds; ++i) {
        mean[i] = 0;
        for (k = 0; k < n; ++k)
            mean[i] += wt[k] * r[k][i] / v1;
    }
    norm = s->mean_age > 0 ? v1 - v2 / v1 : n - 1;
    for (i = 0; i < funds; ++i)
        for (j = 0; j < funds; ++j) {
            double sum = 0;
            for (k = 0; k < n; ++k)
                sum += wt[k] * (r[k][i] - mean[i]) * (r[k][j] - mean[j]);
            cov[i][j] = sum / norm;
        }
    if (s->vol_days > 0) {                           /* correlations kept, volatilities from the last vol_days */
        double recent[MAX_FUNDS];
        int m = s->vol_days;
        for (i = 0; i < funds; ++i) {
            double mu = 0, ss = 0;
            for (k = n - m; k < n; ++k) mu += r[k][i] / m;
            for (k = n - m; k < n; ++k) ss += (r[k][i] - mu) * (r[k][i] - mu);
            recent[i] = sqrt(ss / (m - 1));
        }
        for (i = 0; i < funds; ++i)
            for (j = 0; j < funds; ++j)
                if (i != j)
                    cov[i][j] = cov[i][j] / sqrt(cov[i][i] * cov[j][j]) * recent[i] * recent[j];
        for (i = 0; i < funds; ++i)
            cov[i][i] = recent[i] * recent[i];
    }
    return 1;
}

/* Everything decided at the signal bar `at`. Returns 0 when the history is too short or a price is missing. */
static int decide(const Settings *s, double *const px[], int funds, int at, Answer *out)
{
    double cov[MAX_FUNDS][MAX_FUNDS], sub[MAX_TOP][MAX_TOP], w[MAX_TOP];
    int order[MAX_FUNDS], i, j, picks;
    int need = s->mom_days > s->cov_days ? s->mom_days : s->cov_days;
    if (at < need)
        return 0;
    for (i = 0; i < funds; ++i) {
        double then = px[i][at - s->mom_days], now = px[i][at];
        if (!(then > 0) || !(now > 0))
            return 0;
        out->mom[i] = now / then - 1;
        order[i] = i;
    }
    for (i = 1; i < funds; ++i)                       /* best first; ties keep the list order, as Python's sort */
        for (j = i; j > 0 && out->mom[order[j]] > out->mom[order[j - 1]]; --j) {
            int t = order[j]; order[j] = order[j - 1]; order[j - 1] = t;
        }
    if (!covariance(s, px, funds, at, cov))
        return 0;
    picks = s->top_n < funds ? s->top_n : funds;
    for (i = 0; i < funds; ++i) {
        out->rank[order[i]] = i + 1;
        out->pick[order[i]] = i < picks;
        out->vol[i] = sqrt(cov[i][i] * YEAR);
        out->weight[i] = 0;
    }
    for (i = 0; i < picks; ++i)
        for (j = 0; j < picks; ++j)
            sub[i][j] = cov[order[i]][order[j]];
    weigh(s, picks, sub, w);
    out->invested = 0;
    out->held = 0;
    for (i = 0; i < picks; ++i) {
        out->weight[order[i]] = w[i];
        out->invested += w[i];
        out->held += w[i] > HELD;
    }
    out->port_vol = sqrt(variance_of(picks, sub, w) * YEAR);
    return 1;
}


/* ---- RealTest ---------------------------------------------------------------------------------------------------- */

static double *item(const RTDLL *rt, const char *name)
{
    int i;
    for (i = 0; i < rt->iNumDataItems; ++i)
        if (!_stricmp(rt->pDataItems[i].szName, name))
            return rt->pDataItems[i].pnDataVals;
    return NULL;
}

static double arg(const RTDLL *rt, int k, double fallback)
{
    return k < rt->iNumArgs && !isnan(rt->pnArgs[k]) ? rt->pnArgs[k] : fallback;
}

static int read_settings(const RTDLL *rt, Settings *s)
{
    s->top_n = (int)arg(rt, 1, 5);
    s->mom_days = (int)arg(rt, 2, 126);
    s->cov_days = (int)arg(rt, 3, 60);
    s->vol_days = (int)arg(rt, 4, 0);
    s->mean_age = arg(rt, 5, 0);
    s->method = (int)arg(rt, 6, 1);
    s->vol_target = arg(rt, 7, 0);
    s->every = (int)arg(rt, 8, 0);
    s->daily_risk = arg(rt, 9, 0.01);
    return s->top_n >= 1 && s->top_n <= MAX_TOP && s->mom_days >= 1 && s->mom_days < MAX_WINDOW
        && s->cov_days >= 2 && s->cov_days < MAX_WINDOW && s->vol_days >= 0 && s->vol_days <= s->cov_days
        && s->vol_days != 1 && s->mean_age >= 0 && s->method >= 1 && s->method <= 5 && s->vol_target >= 0
        && (s->every == 0 || s->every == 1) && s->daily_risk > 0;
}

static long day_number(int yyyymmdd)              /* days since 1970-01-01 */
{
    long y = yyyymmdd / 10000, m = yyyymmdd / 100 % 100, d = yyyymmdd % 100, era, yoe, doy;
    y -= m <= 2;
    era = (y >= 0 ? y : y - 399) / 400;
    yoe = y - era * 400;
    doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
    return era * 146097 + yoe * 365 + yoe / 4 - yoe / 100 + doy - 719468;
}

static long period(int yyyymmdd, int every)        /* month (yyyymm) or Monday-to-Sunday week */
{
    long dn = day_number(yyyymmdd);
    return every ? (dn + 3 >= 0 ? (dn + 3) / 7 : (dn + 3 - 6) / 7) : yyyymmdd / 100;
}

static void fill_all(const RTDLL *rt, double *out, double value)
{
    int bar;
    for (bar = 0; bar < rt->iNumBars; ++bar)
        out[bar] = value;
}

void RTDLLCALL DllDataCalc(PRTDLL rt)
{
    static const char *const OUTPUTS[] = {"aaa_rank", "aaa_mom", "aaa_vol", "aaa_pick", "aaa_port_vol",
                                          "aaa_invested", "aaa_held", "aaa_signal"};
    double *px[MAX_FUNDS], *outputs[8], *slot;
    Settings s;
    Answer now = {0}, trial = {0};
    int funds = 0, fund, bar, i, have = 0;
    char name[16];
    if (rt->iNumArgs < 1 || !rt->ppszStrArgs || !rt->ppszStrArgs[0] || _stricmp(rt->ppszStrArgs[0], WANTED_ITEM)
        || rt->iNumBars < 2)
        return;
    for (i = 0; i < MAX_FUNDS; ++i) {
        sprintf_s(name, sizeof name, "px_%d", i + 1);
        if (!(px[i] = item(rt, name)))
            break;
        funds = i + 1;
    }
    slot = item(rt, "slot");
    if (!slot || funds < 1) {
        fill_all(rt, rt->pnDataVals, -1);
        return;
    }
    if (!read_settings(rt, &s)) {
        fill_all(rt, rt->pnDataVals, -2);
        return;
    }
    for (i = 0; i < 8; ++i)
        outputs[i] = item(rt, OUTPUTS[i]);
    fund = (int)slot[rt->iNumBars - 1] - 1;
    if (fund < 0 || fund >= funds)
        return;
    for (bar = 1; bar < rt->iNumBars; ++bar) {
        int fresh = period(rt->pBars[bar].iDate, s.every) != period(rt->pBars[bar - 1].iDate, s.every)
                    && decide(&s, px, funds, bar - 1, &trial);
        if (fresh) {
            now = trial;
            have = 1;
        }
        if (!have)
            continue;
        rt->pnDataVals[bar] = now.weight[fund];
        if (outputs[0]) outputs[0][bar] = now.rank[fund];
        if (outputs[1]) outputs[1][bar] = now.mom[fund];
        if (outputs[2]) outputs[2][bar] = now.vol[fund];
        if (outputs[3]) outputs[3][bar] = now.pick[fund];
        if (outputs[4]) outputs[4][bar] = now.port_vol;
        if (outputs[5]) outputs[5][bar] = now.invested;
        if (outputs[6]) outputs[6][bar] = now.held;
        if (outputs[7]) outputs[7][bar] = fresh;
    }
}
