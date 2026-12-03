// Edge Research cBot side: TEST RIG (cTrader-Bots/CBOT-SIDE.md §6, common/TEST-LIST.md). A trivial strategy that trades on a schedule
// built so that every rule of the harness fires in a 2-month cTrader backtest: an entry about 20 min before every calendar event of the
// symbol (held into the window: flatten, hold without target, far-stop, deferred exits, target back), a Friday entry held into the class
// flat / firm break, and regular signals in every order type in an afternoon slot (caps, guards, trails, exit signals), plus simulated
// restarts and one planted opposite position. It reads the news calendar to place its entries, which no strategy may ever do: it is a
// test tool with no edge and must never run on a live, demo or prop account (TEST.cfg refuses to run live).
using System;
using System.Collections.Generic;
using System.Globalization;
using cAlgo.API;
using EdgeResearch.Common;

namespace cAlgo.Robots
{
    [Robot(TimeZone = TimeZones.UTC, AccessRights = AccessRights.FullAccess)]
    public class ER_RiskTest : Robot
    {
        [Parameter("Firm (config file name)", DefaultValue = "TEST", Group = "Account")] public string Firm { get; set; }
        [Parameter("Stage (TEST: m0, m1, m2, m3, m3far, maxloss)", DefaultValue = "m2", Group = "Account")] public string Stage { get; set; }
        [Parameter("Initial Balance", DefaultValue = 100000, MinValue = 1, Group = "Account")] public double InitialBalance { get; set; }
        [Parameter("Strategies On Account (sqrt sizing)", DefaultValue = 1, MinValue = 1, Group = "Account")] public int StrategiesOnAccount { get; set; }
        [Parameter("cBot Instances On Account", DefaultValue = 1, MinValue = 1, Group = "Account")] public int InstancesOnAccount { get; set; }
        [Parameter("Research Symbol (empty = from config)", DefaultValue = "", Group = "Account")] public string ResearchSymbol { get; set; }
        [Parameter("Run Mode", DefaultValue = ErRunMode.Normal, Group = "Account")] public ErRunMode RunMode { get; set; }
        [Parameter("Day Base Override (yyyy-MM-dd=amount, reset date)", DefaultValue = "", Group = "Account")] public string DayBaseOverride { get; set; }
        [Parameter("Config Folder", DefaultValue = "~/cAlgo/EdgeResearch/firms", Group = "Files")] public string ConfigFolder { get; set; }
        [Parameter("Calendar File", DefaultValue = "~/cAlgo/EdgeResearch/calendar/er-calendar-test.csv", Group = "Files")] public string CalendarFile { get; set; }
        [Parameter("State Folder", DefaultValue = "~/cAlgo/EdgeResearch/state", Group = "Files")] public string StateFolder { get; set; }
        [Parameter("Log Folder", DefaultValue = "~/cAlgo/EdgeResearch/logs", Group = "Files")] public string LogFolder { get; set; }
        [Parameter("Seed Date (UTC, yyyy-MM-dd)", DefaultValue = "2024-03-01", Group = "Strategy")] public string SeedDate { get; set; }
        [Parameter("Trade From (UTC, yyyy-MM-dd)", DefaultValue = "2024-03-01", Group = "Strategy")] public string TradeFrom { get; set; }

        [Parameter("Class (A, B or C)", DefaultValue = "B", Group = "Rig")] public string ClassLetter { get; set; }
        [Parameter("Signal Every N Bars", DefaultValue = 3, MinValue = 1, Group = "Rig")] public int EveryBars { get; set; }
        [Parameter("Order Types (Market or All)", DefaultValue = "All", Group = "Rig")] public string OrderTypes { get; set; }
        [Parameter("Stop ATR", DefaultValue = 1.5, MinValue = 0.05, Group = "Rig")] public double StopAtr { get; set; }
        [Parameter("Target ATR (0 = none)", DefaultValue = 2.0, MinValue = 0, Group = "Rig")] public double TargetAtr { get; set; }
        [Parameter("Hold Bars (0 = none)", DefaultValue = 12, MinValue = 0, Group = "Rig")] public int HoldBars { get; set; }
        [Parameter("Trail ATR (0 = none)", DefaultValue = 1.5, MinValue = 0, Group = "Rig")] public double TrailAtr { get; set; }
        [Parameter("Exit Signal Every N Bars (0 = none)", DefaultValue = 7, MinValue = 0, Group = "Rig")] public int ExitEvery { get; set; }
        [Parameter("Regular Signals UTC, Mon-Thu (HH:mm-HH:mm)", DefaultValue = "13:30-17:30", Group = "Rig")] public string RegularUtc { get; set; }
        [Parameter("Quiet Before Events (min)", DefaultValue = 90, MinValue = 0, Group = "Rig")] public int QuietMin { get; set; }
        [Parameter("Event Entries at T-20 (yes / no)", DefaultValue = "yes", Group = "Rig")] public string EventEntries { get; set; }
        [Parameter("Event Stop ATR, wide", DefaultValue = 6.0, MinValue = 0.1, Group = "Rig")] public double EventWideAtr { get; set; }
        [Parameter("Event Stop ATR, medium", DefaultValue = 2.0, MinValue = 0.1, Group = "Rig")] public double EventMediumAtr { get; set; }
        [Parameter("Event Target ATR", DefaultValue = 3.0, MinValue = 0, Group = "Rig")] public double EventTargetAtr { get; set; }
        [Parameter("Event Hold Minutes, short (ends inside the window)", DefaultValue = 23, MinValue = 0, Group = "Rig")] public int EventHoldShort { get; set; }
        [Parameter("Event Hold Minutes, long", DefaultValue = 120, MinValue = 0, Group = "Rig")] public int EventHoldLong { get; set; }
        [Parameter("Friday Entry UTC (HH:mm, empty = none)", DefaultValue = "18:30", Group = "Rig")] public string FridayUtc { get; set; }
        [Parameter("Friday Stop ATR", DefaultValue = 8.0, MinValue = 0.1, Group = "Rig")] public double FridayAtr { get; set; }
        [Parameter("Test: Restart Every Hours (0 = never)", DefaultValue = 29, MinValue = 0, Group = "Rig")] public double RestartEveryHours { get; set; }
        [Parameter("Test: Foreign Position At (UTC yyyy-MM-dd HH:mm)", DefaultValue = "2024-03-13 10:00", Group = "Rig")] public string ForeignAt { get; set; }

        private ErHarness _h;

        protected override void OnStart()
        {
            var tf = Bars.TimeFrame == TimeFrame.Minute ? 60000L : Bars.TimeFrame == TimeFrame.Minute5 ? 300000L : Bars.TimeFrame == TimeFrame.Minute15 ? 900000L : 3600000L;
            // event times for the rig's schedule: research windows of every tier (M3) for this symbol; window start = T - 6 min
            var starts = new List<long>();
            if (EventEntries.Trim().ToLowerInvariant() == "yes")
            {
                try
                {
                    var cal = NewsCalendar.Load(ErPaths.Expand(CalendarFile));
                    string canon = ResearchSymbol.Trim().Length > 0 ? ResearchSymbol.Trim() : SymbolName;
                    foreach (var w in cal.Windows(canon, "M3", null)) starts.Add(w.Start);
                }
                catch (Exception e) { Print("rig: calendar not readable, no event entries: {0}", e.Message); }
            }
            Print("rig: {0} event windows for its schedule", starts.Count);
            var rig = new RigStrategy(ClassLetter.Trim().ToUpperInvariant()[0], EveryBars, OrderTypes.Trim().ToLowerInvariant() == "all", StopAtr, TargetAtr,
                                      HoldBars * tf, TrailAtr, ExitEvery, Symbol.TickSize, Symbol.Digits)
            {
                EventStarts = starts, QuietMs = QuietMin * 60000L, WideAtr = EventWideAtr, MediumAtr = EventMediumAtr, EventTpAtr = EventTargetAtr,
                HoldShortMs = EventHoldShort * 60000L, HoldLongMs = EventHoldLong * 60000L, FridayAtr = FridayAtr
            };
            rig.SetRegular(RegularUtc);
            rig.SetFriday(FridayUtc);
            _h = new ErHarness(this, rig, new ErSettings
            {
                Firm = Firm, Stage = Stage, InitialBalance = InitialBalance, StrategiesOnAccount = StrategiesOnAccount, InstancesOnAccount = InstancesOnAccount,
                ResearchSymbol = ResearchSymbol, RunMode = RunMode, DayBaseOverride = DayBaseOverride, ConfigFolder = ConfigFolder, CalendarFile = CalendarFile,
                StateFolder = StateFolder, LogFolder = LogFolder, SeedDate = SeedDate, TradeFrom = TradeFrom,
                TestRestartEveryHours = RestartEveryHours, TestForeignAt = ForeignAt
            });
            _h.Start();
        }

        protected override void OnTick() { _h.OnTick(); }
        protected override void OnBarClosed() { _h.OnBarClosed(); }
        protected override void OnTimer() { _h.OnTimer(); }
        protected override void OnStop() { if (_h != null) _h.OnStop(); }
    }

    /// <summary>The rig's schedule, by bar close (UTC):
    /// - event entry: the bar closing at T-20 (14 min before the window opens) of each event: market (every 5th: a limit order 1 ATR
    ///   away, 30 min expiry, so a pending order is alive at the window start), alternating side; stops alternate
    ///   wide / wide / medium / medium (far-stop test), target 3 ATR, hold alternates short (time exit inside the window: deferred) / long
    ///   (survives the window: target back or past target). No trail and no exit signal from T-25 until the window opens.
    /// - Friday entry: the bar closing at the Friday time; wide stop, no target, no time exit; no trail or exit signal for the rest of the day.
    /// - regular signals: Mon-Thu inside the regular slot, never within the quiet time before an event: every N bars, alternating side,
    ///   cycling market / stop / limit, ATR stop and target, time exit, trail, an exit signal every M bars. No edge, by construction.</summary>
    public class RigStrategy : IErStrategy
    {
        private readonly char _cls;
        private readonly int _every, _exitEvery;
        private readonly bool _all;
        private readonly double _stopAtr, _tpAtr, _trailAtr, _tick, _p10;
        private readonly long _holdMs;
        private readonly ErIndicators _ind = new ErIndicators();
        private int _k, _ek, _fk;
        private TimeSpan _regFrom = new TimeSpan(13, 30, 0), _regTo = new TimeSpan(17, 30, 0);
        private TimeSpan? _friday = new TimeSpan(18, 30, 0);
        public List<long> EventStarts = new List<long>();
        public long QuietMs = 90 * 60000L, HoldShortMs = 23 * 60000L, HoldLongMs = 120 * 60000L;
        public double WideAtr = 6, MediumAtr = 2, EventTpAtr = 3, FridayAtr = 8;
        private const long Lead = 14 * 60000L, Protect = 25 * 60000L;

        public RigStrategy(char cls, int every, bool allTypes, double stopAtr, double tpAtr, long holdMs, double trailAtr, int exitEvery, double tick, int digits)
        {
            _cls = cls; _every = every; _all = allTypes; _stopAtr = stopAtr; _tpAtr = tpAtr; _holdMs = holdMs; _trailAtr = trailAtr; _exitEvery = exitEvery;
            _tick = tick; _p10 = Math.Pow(10, digits);
        }

        public void SetRegular(string s)
        {
            var p = (s ?? "").Split('-');
            if (p.Length == 2) { _regFrom = TimeSpan.Parse(p[0].Trim(), CultureInfo.InvariantCulture); _regTo = TimeSpan.Parse(p[1].Trim(), CultureInfo.InvariantCulture); }
        }

        public void SetFriday(string s)
        {
            _friday = string.IsNullOrWhiteSpace(s) ? (TimeSpan?)null : TimeSpan.Parse(s.Trim(), CultureInfo.InvariantCulture);
        }

        public string Id { get { return "TEST-RIG"; } }
        public char Class { get { return _cls; } }
        public int Warmup { get { return 20; } }
        public void OnBar(BarSeries b, int i) { _ind.UpdateAtr(b, i); }

        /// <summary>The first event window start after t, or long.MaxValue.</summary>
        private long NextStart(long t)
        {
            int lo = 0, hi = EventStarts.Count;
            while (lo < hi) { int m = (lo + hi) / 2; if (EventStarts[m] <= t) lo = m + 1; else hi = m; }
            return lo < EventStarts.Count ? EventStarts[lo] : long.MaxValue;
        }

        private bool Protected(BarSeries b, int i)
        {
            long c = b.CloseMs(i);
            long w = NextStart(c - 1);
            if (w != long.MaxValue && w - c <= Protect) return true;               // event entry on its way to the window
            var u = Clock.FromMs(c);
            return _friday.HasValue && u.DayOfWeek == DayOfWeek.Friday && u.TimeOfDay >= _friday.Value;   // Friday hold
        }

        public Intent Decide(BarSeries b, int i)
        {
            double atr = _ind.Atr(i);
            if (double.IsNaN(atr)) return Intent.None;
            long c = b.CloseMs(i);
            var u = Clock.FromMs(c);
            long w = NextStart(c - 1);
            // 1. event entry at about T-20
            if (w != long.MaxValue && w - Lead - b.TfMs < c && c <= w - Lead)
            {
                int k = _ek++;
                int es = k % 2 == 0 ? 1 : -1;
                bool limit = k % 5 == 4;          // every 5th: a limit order 1 ATR away, alive when the window opens (cancelled_block) unless filled
                return new Intent
                {
                    Side = es, OType = limit ? OType.Limit : OType.Market, Price = limit ? Rt(b.C[i] - es * atr) : double.NaN,
                    SlDist = Rt(((k / 2) % 2 == 0 ? WideAtr : MediumAtr) * atr), TpDist = EventTpAtr > 0 ? Rt(EventTpAtr * atr) : double.NaN,
                    ExpiryMs = limit ? 30 * 60000L : 0, HoldMs = k % 2 == 0 ? HoldShortMs : HoldLongMs
                };
            }
            // 2. Friday entry, held into the class flat / firm break
            if (_friday.HasValue && u.DayOfWeek == DayOfWeek.Friday && u.TimeOfDay == _friday.Value)
                return new Intent { Side = _fk++ % 2 == 0 ? 1 : -1, OType = OType.Market, SlDist = Rt(FridayAtr * atr) };
            // 3. regular signals: Mon-Thu, inside the slot, not within the quiet time before an event
            if (u.DayOfWeek < DayOfWeek.Monday || u.DayOfWeek > DayOfWeek.Thursday) return Intent.None;
            if (u.TimeOfDay < _regFrom || u.TimeOfDay > _regTo) return Intent.None;
            if (w != long.MaxValue && w - c <= QuietMs) return Intent.None;
            if (i % _every != 0) return Intent.None;
            _k++;
            int side = _k % 2 == 0 ? 1 : -1;
            int ot = _all ? _k % 3 : OType.Market;
            double off = Rt(0.3 * atr);
            double price = ot == OType.Stop ? b.C[i] + side * off : ot == OType.Limit ? b.C[i] - side * off : double.NaN;
            return new Intent
            {
                Side = side, OType = ot, Price = double.IsNaN(price) ? price : Rt(price), SlDist = Rt(_stopAtr * atr),
                TpDist = _tpAtr > 0 ? Rt(_tpAtr * atr) : double.NaN, ExpiryMs = ot == OType.Limit ? 2 * b.TfMs : 0, HoldMs = _holdMs
            };
        }

        public double TrailLong(BarSeries b, int i) { return _trailAtr > 0 && !Protected(b, i) ? Rt(b.C[i] - _trailAtr * _ind.Atr(i)) : double.NaN; }
        public double TrailShort(BarSeries b, int i) { return _trailAtr > 0 && !Protected(b, i) ? Rt(b.C[i] + _trailAtr * _ind.Atr(i)) : double.NaN; }
        public bool ExitLong(BarSeries b, int i) { return _exitEvery > 0 && i % _exitEvery == 0 && !Protected(b, i); }
        public bool ExitShort(BarSeries b, int i) { return _exitEvery > 0 && i % _exitEvery == 0 && !Protected(b, i); }

        private double Rt(double x) { return Math.Floor(x / _tick + 0.5) / _p10; }
    }
}
