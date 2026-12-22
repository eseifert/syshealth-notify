# Copyright 2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

PYTHON_COMPAT=( python3_{12..15} )

inherit python-single-r1 systemd

DESCRIPTION="Desktop notifications for filesystem, disk and hardware errors"
HOMEPAGE="https://github.com/eseifert/syshealth-notify"

if [[ ${PV} == 9999 ]]; then
	inherit git-r3
	EGIT_REPO_URI="https://github.com/eseifert/syshealth-notify.git"
else
	SRC_URI="https://github.com/eseifert/syshealth-notify/archive/refs/tags/v${PV}.tar.gz -> ${P}.gh.tar.gz"
	KEYWORDS="~amd64"
fi

LICENSE="MIT"
SLOT="0"
REQUIRED_USE="${PYTHON_REQUIRED_USE}"

RDEPEND="
	${PYTHON_DEPS}
	$(python_gen_cond_dep '
		dev-python/dbus-python[${PYTHON_USEDEP}]
	')
"
BDEPEND="${PYTHON_DEPS}"

src_compile() {
	# Nothing to build, the default target of the Makefile runs the tests.
	:
}

src_install() {
	emake DESTDIR="${D}" PREFIX="${EPREFIX}/usr" \
		UNITDIR="$(systemd_get_userunitdir)" install
	python_fix_shebang "${ED}/usr/bin/syshealth-notify"
	einstalldocs
}

pkg_postinst() {
	elog "Start the monitor as your desktop user, not as root:"
	elog "  systemctl --user daemon-reload"
	elog "  systemctl --user enable --now syshealth-notify.service"
	elog "Kernel messages are only monitored if kernel.dmesg_restrict is 0."
}
