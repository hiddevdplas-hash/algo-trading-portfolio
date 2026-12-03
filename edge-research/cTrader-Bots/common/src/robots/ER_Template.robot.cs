// Edge Research finalist cBot TEMPLATE (cTrader-Bots/CBOT-SIDE.md §5). Copy this file to
// common/src/robots/ER_F<NNNN>_<Name>.robot.cs, replace the strategy class with a line-for-line port of the card's module
// (strategies/idea_NNNN_*.py: same intents, same indicators seeded on the same bar), keep the Robot class as it is apart from the
// strategy's own parameters, then run common/assemble.py. Everything else (class rules, entry blocks, news modes M0-M3 with the
// far-stop rule, trade caps, firm limits and guards, sizing, recovery) comes from the harness: never code it into the strategy.
// Live / demo use only after the gates of DESIGN §6.8; backtests first.
using System;
using cAlgo.API;
using EdgeResearch.Common;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.FullAccess)]
    public class ER_Template : Robot
    {
        // ---- account and firm (the same block in every finalist)
        [Parameter("Firm (config file name)", DefaultValue = "FTMO", Group = "Account")] public string Firm { get; set; }
        [Parameter("Stage (as in the config's stages)", DefaultValue = "phase1", Group = "Account")] public string Stage { get; set; }
        [Parameter("Initial Balance", DefaultValue = 100000, MinValue = 1, Group = "Account")] public double InitialBalance { get; set; }
        [Parameter("Strategies On Account (sqrt sizing)", DefaultValue = 1, MinValue = 1, Group = "Account")] public int StrategiesOnAccount { get; set; }
        [Parameter("cBot Instances On Account", DefaultValue = 1, MinValue = 1, Group = "Account")] public int InstancesOnAccount { get; set; }
        [Parameter("Research Symbol (empty = from config)", DefaultValue = "", Group = "Account")] public string ResearchSymbol { get; set; }
        [Parameter("Run Mode", DefaultValue = ErRunMode.Normal, Group = "Account")] public ErRunMode RunMode { get; set; }
        [Parameter("Day Base Override (yyyy-MM-dd=amount, reset date)", DefaultValue = "", Group = "Account")] public string DayBaseOverride { get; set; }
        [Parameter("Config Folder", DefaultValue = "~/cAlgo/EdgeResearch/firms", Group = "Files")] public string ConfigFolder { get; set; }
        [Parameter("Calendar File", DefaultValue = "~/cAlgo/EdgeResearch/calendar/er-calendar.csv", Group = "Files")] public string CalendarFile { get; set; }
        [Parameter("State Folder", DefaultValue = "~/cAlgo/EdgeResearch/state", Group = "Files")] public string StateFolder { get; set; }
        [Parameter("Log Folder", DefaultValue = "~/cAlgo/EdgeResearch/logs", Group = "Files")] public string LogFolder { get; set; }
        [Parameter("Seed Date (UTC, yyyy-MM-dd)", DefaultValue = "2024-01-02", Group = "Strategy")] public string SeedDate { get; set; }
        [Parameter("Trade From (UTC, yyyy-MM-dd)", DefaultValue = "2024-01-02", Group = "Strategy")] public string TradeFrom { get; set; }

        // ---- the strategy's own parameters: the card's frozen values only (no optimisation on live data)
        [Parameter("Channel Bars", DefaultValue = 20, MinValue = 2, Group = "Strategy")] public int ChannelBars { get; set; }
        [Parameter("Stop ATR", DefaultValue = 2.0, MinValue = 0.1, Group = "Strategy")] public double StopAtr { get; set; }
        [Parameter("Target ATR (0 = none)", DefaultValue = 3.0, MinValue = 0, Group = "Strategy")] public double TargetAtr { get; set; }
        [Parameter("Hold Hours (0 = none)", DefaultValue = 24, MinValue = 0, Group = "Strategy")] public double HoldHours { get; set; }
        [Parameter("Trail ATR (0 = none)", DefaultValue = 2.5, MinValue = 0, Group = "Strategy")] public double TrailAtr { get; set; }

        private ErHarness _h;

        protected override void OnStart()
        {
            var strategy = new TemplateStrategy(ChannelBars, StopAtr, TargetAtr, HoldHours, TrailAtr, Symbol.TickSize, Symbol.Digits);
            _h = new ErHarness(this, strategy, new ErSettings
            {
                Firm = Firm, Stage = Stage, InitialBalance = InitialBalance, StrategiesOnAccount = StrategiesOnAccount, InstancesOnAccount = InstancesOnAccount,
                ResearchSymbol = ResearchSymbol, RunMode = RunMode, DayBaseOverride = DayBaseOverride, ConfigFolder = ConfigFolder, CalendarFile = CalendarFile,
                StateFolder = StateFolder, LogFolder = LogFolder, SeedDate = SeedDate, TradeFrom = TradeFrom
            });
            _h.Start();
        }

        protected override void OnTick() { _h.OnTick(); }
        protected override void OnBarClosed() { _h.OnBarClosed(); }
        protected override void OnTimer() { _h.OnTimer(); }
        protected override void OnStop() { if (_h != null) _h.OnStop(); }
    }

    /// <summary>EXAMPLE strategy (replace): Donchian breakout with a stop order, ATR stop and target, time exit and ATR trail.
    /// It shows every intent field; it is not a candidate and was never tested.</summary>
    public class TemplateStrategy : IErStrategy
    {
        private readonly int _n;
        private readonly double _stopAtr, _tpAtr, _trailAtr, _tick, _p10;
        private readonly long _holdMs;
        private readonly ErIndicators _ind = new ErIndicators();

        public TemplateStrategy(int channelBars, double stopAtr, double targetAtr, double holdHours, double trailAtr, double tick, int digits)
        {
            _n = channelBars; _stopAtr = stopAtr; _tpAtr = targetAtr; _holdMs = (long)(holdHours * 3600000); _trailAtr = trailAtr;
            _tick = tick; _p10 = Math.Pow(10, digits);
        }

        public string Id { get { return "IDEA-0000-v1"; } }     // the card id and version: part of the order label, never reused
        public char Class { get { return 'B'; } }               // the card's class
        public int Warmup { get { return Math.Max(_n, 14) + 1; } }

        public void OnBar(BarSeries b, int i) { _ind.UpdateAtr(b, i); }

        public Intent Decide(BarSeries b, int i)
        {
            double atr = _ind.Atr(i);
            if (double.IsNaN(atr) || i < _n) return Intent.None;
            double hi = double.MinValue, lo = double.MaxValue;
            for (int j = i - _n + 1; j <= i; j++) { hi = Math.Max(hi, b.H[j]); lo = Math.Min(lo, b.L[j]); }
            int side = b.C[i] > (hi + lo) / 2 ? 1 : -1;
            return new Intent
            {
                Side = side, OType = OType.Stop, Price = Rt(side > 0 ? hi + _tick : lo - _tick), SlDist = Rt(_stopAtr * atr),
                TpDist = _tpAtr > 0 ? Rt(_tpAtr * atr) : double.NaN, ExpiryMs = 0, HoldMs = _holdMs
            };
        }

        public double TrailLong(BarSeries b, int i) { return _trailAtr > 0 ? b.C[i] - _trailAtr * _ind.Atr(i) : double.NaN; }
        public double TrailShort(BarSeries b, int i) { return _trailAtr > 0 ? b.C[i] + _trailAtr * _ind.Atr(i) : double.NaN; }
        public bool ExitLong(BarSeries b, int i) { return false; }
        public bool ExitShort(BarSeries b, int i) { return false; }

        private double Rt(double x) { return Math.Floor(x / _tick + 0.5) / _p10; }
    }
}
